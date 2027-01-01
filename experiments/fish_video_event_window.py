"""Verify a declared event-timecode review against pinned local videos.

No model execution, frame-level taxon assignment or split membership.
Only aggregate counts are printed. The documentary sample remains distinct
from event-review samples, even if the video content visibly names a species.
"""
import argparse
from collections import Counter
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from finder_audit.video_frame_preflight import event_review_indices, MAX_BYTES


def run(root, manifest, pin):
    # The manifest and raw media are private research inputs, not dataset labels.
    raw = manifest.read_bytes()
    if len(raw) > 64_000 or sha256(raw).hexdigest() != pin:
        raise ValueError("Manifest pin mismatch")
    obj = json.loads(raw)
    if (set(obj) != {"schema", "source_fps", "offset_frames", "source_records"}
            or obj["schema"] != "finder-fec-event-review-v1"):
        raise ValueError("Unexpected review manifest")
    records = obj["source_records"]
    if not isinstance(records, list) or not 1 <= len(records) <= 32:
        raise ValueError("Bounded source list required")
    seen, counts = set(), Counter()
    formats = Counter()
    for r in records:
        if set(r) != {"file", "bytes", "sha256", "start", "end", "document"}:
            raise ValueError("Unexpected clip record")
        name = r["file"]
        if (not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_-]+\.mp4", name)
                or name in seen or type(r["bytes"]) is not int
                or not 0 < r["bytes"] <= MAX_BYTES):
            raise ValueError("Invalid or repeated source")
        seen.add(name)
        p = root / name
        if p.is_symlink() or not p.is_file() or p.stat().st_size != r["bytes"]:
            raise ValueError("Source size/type mismatch")
        # Decode a private immutable copy after checking its bytes.
        data = p.read_bytes()
        if len(data) != r["bytes"] or sha256(data).hexdigest() != r["sha256"]:
            raise ValueError("Source digest mismatch")
        with tempfile.TemporaryDirectory(prefix="event-window-") as tmp:
            clip = Path(tmp) / "source.mp4"
            clip.write_bytes(data)
            info = json.loads(subprocess.check_output(
                ["ffprobe", "-v", "error", "-select_streams", "v",
                 "-show_entries", "stream=time_base,avg_frame_rate,width,height:frame=best_effort_timestamp",
                 "-of", "json", str(clip)], timeout=30))
            if len(info["streams"]) != 1:
                raise ValueError("Exactly one video stream required")
            stream = info["streams"][0]
            fps = obj["source_fps"]
            if (Fraction(stream["avg_frame_rate"]) != fps or
                    not 0 < stream["width"] * stream["height"] <= 4096*2160):
                raise ValueError("Video rate or dimensions mismatch")
            pts = [f["best_effort_timestamp"] for f in info["frames"]]
            plan = event_review_indices(pts, Fraction(stream["time_base"]), fps,
                                        r["start"], r["end"], obj["offset_frames"], r["document"])
            indices = sorted([plan["document_index"], *plan["review_indices"]])
            if len(indices) != 6:
                raise ValueError("Fixed six-frame review required in this replay")
            select = "+".join(f"eq(n\\,{n})" for n in indices)
            common = ["ffmpeg", "-v", "error"]
            subprocess.run(common+["-i",str(clip),"-map","0:v:0","-an",
                "-vf",f"select={select}","-fps_mode","passthrough","-threads","1",
                str(Path(tmp)/"exact-%02d.png")], check=True, timeout=60)
            for i, idx in enumerate(indices, 1):
                seconds = str(idx / fps)
                other = Path(tmp)/"seek.png"
                subprocess.run(common+["-y","-ss",seconds,"-i",str(clip),
                    "-map","0:v:0","-an","-frames:v","1","-threads","1",str(other)],
                    check=True, timeout=30)
                exact = Path(tmp)/f"exact-{i:02d}.png"
                counts["exact_seek_matches"] += int(exact.read_bytes() == other.read_bytes())
                counts["extracted_frames"] += 1
            counts["verified_clips"] += 1
            counts["decoded_timeline_frames"] += len(pts)
            counts["documentary_samples"] += 1
            counts["review_samples"] += len(plan["review_indices"])
            counts["samples_within_declared_event"] += plan["samples_within_event"]
            counts["frames_outside_event_for_context"] += (
                len(plan["review_indices"]) - plan["samples_within_event"])
            formats[f"{stream['width']}x{stream['height']}@{fps}"] += 1
    return {"schema":"finder-video-event-window-development-v1", **counts,
            "format_counts":dict(sorted(formats.items())),
            "frame_species_labels_emitted":False, "model_eligible":False,
            "group_independence_certified":False, "training_performed":False,
            "scientific_validation":False}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--raw-root",type=Path,required=True)
    p.add_argument("--manifest",type=Path,required=True)
    p.add_argument("--manifest-sha256",required=True)
    a=p.parse_args(argv)
    try:
        result=run(a.raw_root,a.manifest,a.manifest_sha256)
    except (OSError,ValueError,TypeError,KeyError,subprocess.SubprocessError):
        print("Event window replay blocked: incorrect inputs or runtime.",file=sys.stderr)
        return 2
    print(json.dumps(result,sort_keys=True,indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
