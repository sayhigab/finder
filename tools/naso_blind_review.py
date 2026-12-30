#!/usr/bin/env python3
"""Generate a private, offline, label-free F1 human review package.

An explicit index is a transport allowlist, not scientific or rights evidence.
This is intentionally separate from the finder-audit product CLI.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import stat
import struct
import sys
import zlib

from PIL import Image

MAX_INDEX = 1_000_000
MAX_IMAGES = 500
MAX_IMAGE = 32 * 1024 * 1024
MAX_PIXELS = 25_000_000
ID = re.compile(r"[0-9a-f]{16}")
SHA = re.compile(r"[0-9a-f]{64}")
SIGNATURE = b"\x89PNG\r\n\x1a\n"
FIELDS = (
    ("whole_lateral", "Whole lateral outline"),
    ("head_profile", "Head profile / rostrum"),
    ("flank_pattern", "Flank pattern"),
    ("peduncle_plates", "Distinct peduncle structures"),
    ("caudal_shape", "Caudal outline"),
    ("dorsal_pigment", "Dorsal fin pigmentation"),
    ("anal_pigment", "Anal fin pigmentation"),
)
CHOICES = (
    ("domain", "Observed modality", ["underwater_live_visible", "non_underwater", "uncertain"]),
    ("focal_subject", "Focal subject", ["single_clear", "multiple_or_ambiguous", "none_or_uncertain"]),
    ("focal_sufficient", "Single focal fish sufficient for morphology?", ["yes", "no", "uncertain"]),
    ("any_fish_in_frame", "Any fish in frame?", ["present", "absent_apparent", "uncertain"]),
    ("organism_type", "Focal organism", ["fish", "non_fish", "indeterminate"]),
    ("any_naso_in_frame", "Any possible Naso (including secondary fish)?",
     ["possible", "not_supported", "not_visible", "uncertain"]),
    ("best_support", "Provisional hypothesis (optional)",
     ["Naso_possible", "other_fish", "non_fish", "indeterminate"]),
    ("rostrum_state", "Rostrum state", ["none_visible", "short_rounded", "short_pointed",
                                      "long_pointed", "bulbous", "indeterminate"]),
    ("caudal_state", "Caudal state", ["forked", "lunate", "truncate", "rounded", "other", "indeterminate"]),
    ("identifying_text_apparent", "Visible identifying text compromises blinding?",
     ["yes", "no", "uncertain"]),
)
TEXT = (
    ("flank_state", "Literal flank pattern"),
    ("plate_state", "Literal peduncle structures, or indeterminate"),
    ("dorsal_state", "Literal dorsal pigment"),
    ("anal_state", "Literal anal pigment"),
    ("alternatives", "Optional taxonomic alternatives"),
    ("note", "Justification, ambiguity, orientation, masking, image quality"),
)


class ReviewError(ValueError):
    pass


def _absolute_without_symlinks(path: Path, *, exists: bool = True) -> Path:
    """Reject aliases and symlinks, rather than resolving through them."""
    if ".." in path.parts:
        raise ReviewError("Parent traversal is not allowed.")
    path = Path(os.path.abspath(path))
    for ancestor in reversed((path, *path.parents)):
        try:
            mode = ancestor.lstat().st_mode
        except FileNotFoundError:
            if not exists and ancestor == path:
                continue
            raise ReviewError("A required path does not exist.") from None
        if stat.S_ISLNK(mode):
            raise ReviewError("Symlink paths are not allowed.")
    return path


def _outside_git(*paths: Path) -> None:
    for path in paths:
        for ancestor in (path, *path.parents):
            marker = ancestor / ".git"
            if (marker.exists() or marker.is_symlink() or
                    ((ancestor / "HEAD").is_file() and (ancestor / "objects").is_dir()
                     and (ancestor / "refs").is_dir())):
                raise ReviewError("Private index, images and output must be outside Git repositories.")


def _read_regular(path: Path, limit: int, *, dir_fd: int | None = None) -> bytes:
    # No following final-component symlinks. Reject hardlinks and special files.
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=dir_fd)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > limit:
            raise ReviewError("Input must be a bounded regular, unlinked file.")
        with os.fdopen(fd, "rb", closefd=False) as stream:
            data = stream.read(limit + 1)
        if len(data) > limit:
            raise ReviewError("Input exceeds size limit.")
        return data
    finally:
        os.close(fd)


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ReviewError("Duplicate index key.")
        result[key] = value
    return result


def read_index(path: Path) -> list[tuple[str, str]]:
    data = _read_regular(path, MAX_INDEX)
    result = []
    seen = set()
    hashes = set()
    for line in data.decode("utf-8").splitlines():
        if not line.strip():
            raise ReviewError("Empty index lines are not allowed.")
        row = json.loads(line, object_pairs_hook=_unique_object)
        if not isinstance(row, dict) or set(row) != {"id", "sha256"}:
            raise ReviewError("Index accepts only id and sha256.")
        image_id, digest = row["id"], row["sha256"]
        if not isinstance(image_id, str) or not ID.fullmatch(image_id):
            raise ReviewError("Invalid blinded ID.")
        if not isinstance(digest, str) or not SHA.fullmatch(digest):
            raise ReviewError("Invalid SHA-256.")
        if image_id in seen or digest in hashes:
            raise ReviewError("Duplicate ID or image digest in index.")
        seen.add(image_id)
        hashes.add(digest)
        result.append((image_id, digest))
    if not 1 <= len(result) <= MAX_IMAGES:
        raise ReviewError("Index must contain 1 to 500 images.")
    return result


def blind_png(data: bytes) -> bytes:
    """Copy only pixel-essential PNG chunks; never inspect ancillary payloads.

    No EXIF, comments, text, profiles, timestamps, private chunks, or trailers
    leave the source. Animation is rejected. Color management chunks are removed
    too: the package is a review derivative, not calibrated color evidence.
    """
    if not data.startswith(SIGNATURE):
        raise ReviewError("Expected PNG.")
    output = bytearray(SIGNATURE)
    pos = len(SIGNATURE)
    first = True
    ended = False
    while pos < len(data):
        if len(data) - pos < 12:
            raise ReviewError("Invalid PNG structure.")
        length = struct.unpack_from(">I", data, pos)[0]
        end = pos + length + 12
        if end > len(data):
            raise ReviewError("Invalid PNG chunk size.")
        kind = data[pos + 4:pos + 8]
        if not all(65 <= byte <= 90 or 97 <= byte <= 122 for byte in kind):
            raise ReviewError("Invalid PNG chunk type.")
        crc = struct.unpack_from(">I", data, end - 4)[0]
        if zlib.crc32(data[pos + 4:end - 4]) & 0xffffffff != crc:
            raise ReviewError("Invalid PNG checksum.")
        if first:
            if kind != b"IHDR" or length != 13:
                raise ReviewError("PNG header missing.")
            width, height = struct.unpack_from(">II", data, pos + 8)
            if width < 1 or height < 1 or width * height > MAX_PIXELS:
                raise ReviewError("PNG dimensions exceed review limit.")
        elif kind == b"IHDR":
            raise ReviewError("Duplicate PNG header.")
        first = False
        if kind in (b"acTL", b"fcTL", b"fdAT"):
            raise ReviewError("Animated PNGs are not accepted.")
        if kind in (b"IHDR", b"PLTE", b"IDAT", b"IEND", b"tRNS"):
            output.extend(data[pos:end])
        elif kind[0] < 97:  # unknown critical chunk
            raise ReviewError("Unsupported critical PNG chunk.")
        if kind == b"IEND":
            if length != 0 or end != len(data):
                raise ReviewError("PNG trailer is not accepted.")
            ended = True
            break
        pos = end
    if not ended:
        raise ReviewError("PNG end missing.")
    result = bytes(output)
    # Decode only the stripped derivative, never its source metadata.
    with Image.open(io.BytesIO(result)) as im:
        if im.format != "PNG":
            raise ReviewError("Invalid PNG derivative.")
        im.verify()
    with Image.open(io.BytesIO(result)) as im:
        im.load()
    return result


def empty_row(image_id: str) -> dict:
    return {
        "id": image_id,
        "review_status": "draft",
        **{key: "" for key, _ in FIELDS},
        **{key: "" for key, _, _ in CHOICES},
        **{key: "" for key, _ in TEXT},
    }


def _new_file(path: Path, content: bytes) -> None:
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(content)


def generate(index: Path, images: Path, output: Path) -> int:
    if os.name != "posix" or not hasattr(os, "O_NOFOLLOW"):
        raise ReviewError("This private package generator requires POSIX file permissions.")
    index = _absolute_without_symlinks(index)
    images = _absolute_without_symlinks(images)
    output = _absolute_without_symlinks(output, exists=False)
    _outside_git(index.parent, images, output.parent)
    if not images.is_dir() or not output.parent.is_dir():
        raise ReviewError("Expected an image directory and existing output parent.")
    parent_info = output.parent.stat()
    if parent_info.st_uid != os.geteuid() or stat.S_IMODE(parent_info.st_mode) & 0o077:
        raise ReviewError("Output parent must already be owner-only and owned by the current user.")
    if output.exists():
        raise ReviewError("Output directory must not already exist.")
    if output == images or images in output.parents:
        raise ReviewError("Output must be separate from the image directory.")
    records = read_index(index)
    root_fd = os.open(images, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    created = False
    try:
        output.mkdir(mode=0o700)
        created = True
        (output / "images").mkdir(mode=0o700)
        for image_id, digest in records:
            data = _read_regular(Path(image_id + ".png"), MAX_IMAGE, dir_fd=root_fd)
            if hashlib.sha256(data).hexdigest() != digest:
                raise ReviewError("Input checksum does not match the explicit blind index.")
            _new_file(output / "images" / (image_id + ".png"), blind_png(data))
        rows = [empty_row(image_id) for image_id, _ in records]
        _new_file(output / "review-draft.jsonl", "".join(
            json.dumps(row, ensure_ascii=False) + "\n" for row in rows
        ).encode("utf-8"))
        _new_file(output / "index.html", render_html(rows).encode("utf-8"))
        return len(records)
    except BaseException:
        if created:
            shutil.rmtree(output)
        raise
    finally:
        os.close(root_fd)


def render_html(rows: list[dict]) -> str:
    config = json.dumps({"rows": rows, "scores": FIELDS, "choices": CHOICES, "text": TEXT},
                        ensure_ascii=True).replace("<", "\\u003c")
    return HTML.replace("__REVIEW_CONFIG__", config)


HTML = r"""<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src 'self' file:; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'none'; form-action 'none'; base-uri 'none'; object-src 'none'">
<title>Private blind morphology review</title>
<style>
body{font:16px system-ui,sans-serif;color:#edeef0;background:#151a22;margin:0}
main{max-width:1200px;margin:auto;padding:1rem} h1{font-size:1.45rem}
strong{color:#fff} .notice{background:#302921;border-left:4px solid #d2a45f;padding:.7rem}
.grid{display:grid;grid-template-columns:minmax(0,1.35fr) minmax(0,1fr);gap:1rem}
img{width:100%;height:auto;max-height:70vh;object-fit:contain;background:#0a0c10}
fieldset{border:1px solid #596273;margin:.7rem 0;padding:.8rem}
label{display:block;margin:.65rem 0} select,textarea,button{font:inherit;color:#eee;background:#242d39;border:1px solid #737e8d;padding:.4rem}
select,textarea{box-sizing:border-box;width:100%}textarea{min-height:3rem}
button{cursor:pointer;margin:.25rem 0}button:disabled{opacity:.5}
@media(max-width:760px){.grid{grid-template-columns:1fr}img{max-height:55vh}}
</style>
<main>
<h1>Private blind morphology review</h1>
<p class="notice"><strong>Private local draft.</strong> No network calls, upload, submission or autosave.
Do not share this package or download with anyone without separate authorization.
Store the exported JSONL privately; browser downloads may land in a shared or synchronized folder.
Refreshing or closing this page loses unsaved entries.</p>
<p><strong>O</strong> = sufficient visible detail for that specific feature;
<strong>N</strong> = region not visible, cropped, occluded or whole lateral view not available;
<strong>I</strong> = ambiguous, blurred, dark, or unassessable. If no fish is recognizable, mark all seven fields I.
When a feature is N/I, record its state as indeterminate or leave it blank; never invent a state.
Do not infer behind masks. Describe the visible color, not presumed live color. Distinguish apparent absence
from uncertainty; do not infer absence from failure to identify. Do not pool features from different fish.
Taxonomic hypotheses are optional, provisional and not expert validation. No label or evidence of training eligibility is assigned.</p>
<div><button type="button" id="prev">Previous</button> <button type="button" id="next">Next</button>
<span id="counter" aria-live="polite"></span>
<button type="button" id="download">Download private draft (JSONL)</button>
<span id="progress" aria-live="polite"></span></div>
<div class="grid"><section><h2 id="imageid"></h2><img id="photo" alt="Blinded review image"><p>Inspect the entire frame, including secondary fish. Only the randomly assigned ID is displayed.</p></section>
<section aria-label="Review form" id="editor"></section></div>
</main>
<script>
"use strict";
const cfg = __REVIEW_CONFIG__;
const rows = cfg.rows;
let current = 0;
const byId = id => document.getElementById(id);
const editor = byId("editor");
function updateProgress() {
    const completed = rows.filter(r => cfg.scores.every(([k]) => ["O","N","I"].includes(r[k]))
      && ["underwater_live_visible","non_underwater","uncertain"].includes(r.domain)
      && !!r.focal_subject && !!r.any_fish_in_frame && !!r.any_naso_in_frame && !!r.note.trim()).length;
    byId("progress").textContent = completed + " / " + rows.length + " score sets with context and justification";
}
function group(title) {
    const field = document.createElement("fieldset"), legend = document.createElement("legend");
    legend.textContent = title; field.append(legend); editor.append(field); return field;
}
function addField(parent, key, title, choices) {
    const label = document.createElement("label");
    label.textContent = title;
    const input = document.createElement(choices ? "select" : "textarea");
    input.id = "field-" + key;
    if (choices) for (const item of ["", ...choices]) {
        const option = document.createElement("option"); option.value = item; option.textContent = item || "Not recorded";
        input.append(option);
    }
    if (!choices) input.maxLength = 4000;
    input.value = rows[current][key];
    input.addEventListener("input", () => { rows[current][key] = input.value; updateProgress(); });
    label.append(input); parent.append(label);
}
function show() {
    const row = rows[current];
    byId("imageid").textContent = row.id;
    byId("photo").src = "images/" + row.id + ".png";
    byId("photo").alt = "Blinded image " + row.id;
    byId("counter").textContent = (current + 1) + " / " + rows.length;
    byId("prev").disabled = current === 0; byId("next").disabled = current === rows.length - 1;
    editor.replaceChildren();
    let field = group("Seven visibility judgments");
    for (const [key, title] of cfg.scores) addField(field,key,title,["O","N","I"]);
    field = group("Context and optional hypothesis");
    for (const [key, title, choices] of cfg.choices) addField(field,key,title,choices);
    field = group("Literal evidence and reasoning");
    for (const [key, title] of cfg.text) addField(field,key,title,null);
    updateProgress();
}
byId("prev").addEventListener("click", () => { if(current > 0){current--;show();} });
byId("next").addEventListener("click", () => { if(current < rows.length-1){current++;show();} });
byId("download").addEventListener("click", () => {
    if (!window.confirm("Download a PRIVATE draft? Keep it in an owner-only nonsynchronized folder. Do not forward or publish without separate approval.")) return;
    const blob = new Blob([rows.map(row => JSON.stringify(row)).join("\n")+"\n"], {type:"application/x-ndjson"});
    const link = document.createElement("a"); const url = URL.createObjectURL(blob);
    link.href = url; link.download = "private-review-draft.jsonl"; link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
});
show();
</script>
</html>"""


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index", required=True, type=Path, help="private JSONL allowlist (id, sha256 only)")
    parser.add_argument("--images", required=True, type=Path, help="private directory of <id>.png files")
    parser.add_argument("--output", required=True, type=Path, help="new private review package outside Git")
    args = parser.parse_args(argv)
    try:
        count = generate(args.index, args.images, args.output)
    except (OSError, ValueError, SyntaxError) as exc:
        # Do not print source path, row content, untrusted parser details or metadata.
        print("Private package not generated: " + (str(exc) if isinstance(exc, ReviewError)
                                                     else type(exc).__name__), file=sys.stderr)
        return 2
    print(f"Private review draft package created for {count} images. No delivery or eligibility assigned.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
