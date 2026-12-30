"""Private deterministic Naso F1 paired views from a reviewed binary mask.

No automatic segmentation, inference, inpainting or eligibility promotion.
POSIX only: fail closed when owner-only, non-Git and no-symlink I/O is unavailable.
"""
import argparse
from contextlib import contextmanager
import io
import json
import os
from pathlib import Path
import re
import stat
import warnings
import zlib

import numpy as np
import PIL
from PIL import Image, ImageOps, features

from . import naso_field_head as h

RULE = {
    "schema": "finder-naso-field-views-rule-v1",
    "source": "single_frame_RGB_JPEG_or_PNG",
    "orientation": "Pillow_EXIF_transpose_original_only",
    "mask": "manual_reviewed_binary_PNG_mode_1_or_L_0_255_already_oriented",
    "dimension": "preserve_original_EXIF_oriented_dimensions_no_resize",
    "fill_RGB": list(h.FILL),
    "output": "RGB_PNG_lossless_no_metadata_compress_level_6_optimize_false",
    "allow_automatic_contour_or_inpainting": False,
    "pillow_version": PIL.__version__,
    "numpy_version": np.__version__,
    "zlib_runtime_version": zlib.ZLIB_RUNTIME_VERSION,
    "pillow_jpeg_codec_version": features.version_codec("jpg"),
    "pillow_zlib_codec_version": features.version_codec("zlib"),
}
APPROVAL_SCHEMA = "finder-naso-field-views-private-approval-v1"
RECEIPT_SCHEMA = "finder-naso-field-views-private-receipt-v1"
MAX_APPROVAL = 64_000
MAX_EVIDENCE = 16 * 1024 * 1024
BASENAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}\Z")
OUTPUTS = ("full_frame.png", "fish_only.png", "background_only.png")


def _name(value):
    if not isinstance(value, str) or BASENAME.fullmatch(value) is None or value in (".", "..", ".git"):
        raise h.NasoFieldError("Only simple private-root basenames are allowed")
    return value


def _private_mode(info, kind):
    if info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise h.NasoFieldError(f"{kind} must be owned by the current user and owner-only")


def _exists_at(fd, name):
    try:
        os.stat(name, dir_fd=fd, follow_symlinks=False)
    except FileNotFoundError:
        return False
    return True


def _nongit(fd):
    # Worktrees and ordinary repositories have .git (file OR directory).
    # Also reject bare repositories with the standard layout.
    if (_exists_at(fd, ".git") or
            all(_exists_at(fd, n) for n in ("HEAD", "objects", "refs"))):
        raise h.NasoFieldError("Private root must not be within a Git repository")


@contextmanager
def _root_fd(root):
    if os.name != "posix" or not hasattr(os, "O_NOFOLLOW") or not hasattr(os, "O_DIRECTORY"):
        raise h.NasoFieldError("Private view preparation requires POSIX owner-only no-symlink I/O")
    p = Path(root)
    if not p.is_absolute() or p == Path("/") or ".." in p.parts or ".git" in p.parts:
        raise h.NasoFieldError("Use an absolute existing private root outside Git")
    fd = None
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    try:
        fd = os.open("/", flags)
        _nongit(fd)
        for component in p.parts[1:]:
            new = os.open(component, flags, dir_fd=fd)
            os.close(fd)
            fd = new
            _nongit(fd)
        _private_mode(os.fstat(fd), "Private root")
        yield fd
    except OSError:
        raise h.NasoFieldError("Private root inaccessible or unsafe") from None
    finally:
        if fd is not None:
            os.close(fd)


def _private_read(fd, name, bound, kind):
    name = _name(name)
    rawfd = None
    try:
        # Avoid blocking on FIFOs; regular-file check before read.
        rawfd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
        info = os.fstat(rawfd)
        _private_mode(info, kind)
        if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
                or not 0 < info.st_size <= bound):
            raise h.NasoFieldError(f"Invalid private {kind} file")
        with os.fdopen(rawfd, "rb") as stream:
            rawfd = None
            data = stream.read(bound + 1)
            after = os.fstat(stream.fileno())
            if (info.st_size, info.st_mtime_ns, info.st_ctime_ns, info.st_nlink) != (
                    after.st_size, after.st_mtime_ns, after.st_ctime_ns, after.st_nlink):
                raise h.NasoFieldError(f"Private {kind} changed during read")
        if not 0 < len(data) <= bound:
            raise h.NasoFieldError(f"Invalid private {kind} file size")
        return data
    except OSError:
        raise h.NasoFieldError(f"Private {kind} missing or unsafe") from None
    finally:
        if rawfd is not None:
            os.close(rawfd)


def _pin(data, expected, kind):
    if not h._sha(expected) or h._digest(data) != expected:
        raise h.NasoFieldError(f"Private {kind} does not match independent SHA-256 pin")


def _approval(data):
    app = h._json(data, "view approval")
    required = {"schema", "rule", "asset_id", "split", "label_kind",
                "original_sha256", "mask_sha256", "selection_review_evidence_sha256",
                "manual_binary_mask_reviewed", "selected_test_fish_before_model_output",
                "approval_effective"}
    if set(app) != required:
        raise h.NasoFieldError("Invalid private view approval fields")
    if (app["schema"] != APPROVAL_SCHEMA or h._canonical(app["rule"]) != h._canonical(RULE)
            or not h._sha(app["asset_id"]) or app["split"] != "test"
            or app["label_kind"] not in ("target", "unseen_congener", "other_fish")
            or any(app[key] is not True for key in ("manual_binary_mask_reviewed",
                                                    "selected_test_fish_before_model_output",
                                                    "approval_effective"))
            or any(not h._sha(app[key]) for key in ("original_sha256", "mask_sha256",
                                                    "selection_review_evidence_sha256"))):
        raise h.NasoFieldError("Independent pre-model test fish and manual mask approval required")
    return app


def _image(data, *, mask=False):
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            with Image.open(io.BytesIO(data)) as image:
                if (image.format not in ({"PNG"} if mask else {"JPEG", "PNG"})
                        or getattr(image, "n_frames", 1) != 1
                        or not 0 < image.width*image.height <= h.MAX_IMAGE_PIXELS):
                    raise h.NasoFieldError("Unsafe or unsupported bounded view input")
                image.verify()
            with Image.open(io.BytesIO(data)) as image:
                if mask:
                    # The manually annotated mask must already be in the
                    # oriented coordinate system; never transpose or resize it.
                    if image.mode not in ("1", "L") or image.getexif() or "exif" in image.info:
                        raise h.NasoFieldError("Mask must be an unoriented binary grayscale PNG")
                    image.load()
                    result = image.convert("L")
                else:
                    # Exclude transparency, CMYK, palette, etc. to preserve
                    # exactly the decoded RGB values rather than color-transform.
                    if image.mode != "RGB" or "transparency" in image.info:
                        raise h.NasoFieldError("Original must be opaque RGB")
                    orientation = image.getexif().get(274, 1)
                    if type(orientation) is not int or not 1 <= orientation <= 8:
                        raise h.NasoFieldError("Invalid original EXIF orientation")
                    result = ImageOps.exif_transpose(image)
                    result.load()
                # Drop EXIF/ICC/text/dpi and all metadata from output images;
                # preserve exactly decoded RGB/L pixel bytes.
                return Image.frombytes(result.mode, result.size, result.tobytes())
    except (OSError, SyntaxError, ValueError, TypeError, OverflowError, Warning, Image.DecompressionBombError):
        raise h.NasoFieldError("Invalid, unsafe or unsupported original or mask image") from None


def _png(image):
    stream = io.BytesIO()
    image.save(stream, format="PNG", optimize=False, compress_level=6)
    raw = stream.getvalue()
    if not 0 < len(raw) <= h.MAX_IMAGE_BYTES:
        raise h.NasoFieldError("View exceeds the frozen encoder byte bound")
    return raw


def _views(original, mask):
    rgb, binary = _image(original), _image(mask, mask=True)
    if rgb.size != binary.size:
        raise h.NasoFieldError("Mask must match oriented original dimensions exactly")
    pixels = np.asarray(binary)
    if not np.all((pixels == 0) | (pixels == 255)):
        raise h.NasoFieldError("Mask contains nonbinary values")
    fish_count = int(np.count_nonzero(pixels))
    total = rgb.width*rgb.height
    if not 0 < fish_count < total:
        raise h.NasoFieldError("Mask must contain both fish and background pixels")
    neutral = Image.new("RGB", rgb.size, h.FILL)
    fish = Image.composite(rgb, neutral, binary)
    background = Image.composite(neutral, rgb, binary)
    encoded = tuple(_png(im) for im in (rgb, fish, background))
    # Matching views are invalid when an original region is already entirely
    # neutral and a view degenerates to another output. Never silently collapse.
    if len({h._digest(raw) for raw in encoded}) != 3:
        raise h.NasoFieldError("Paired output bytes must be distinct")
    return dict(zip(OUTPUTS, encoded)), rgb.size, fish_count


def _write_new_dir(rootfd, name, outputs, receipt):
    name = _name(name)
    directory = None
    try:
        os.mkdir(name, mode=0o700, dir_fd=rootfd)
        directory = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=rootfd)
        _private_mode(os.fstat(directory), "Private output directory")
        for filename, data in (*outputs.items(),
                               ("receipt.json", (h._canonical(receipt)+"\n").encode("utf-8"))):
            fd = os.open(filename, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                         0o600, dir_fd=directory)
            with os.fdopen(fd, "wb") as stream:
                stream.write(data)
    except OSError:
        raise h.NasoFieldError("Private output creation failed; existing output is never overwritten") from None
    finally:
        if directory is not None:
            os.close(directory)


def prepare(*, private_root, approval, approval_sha256, approval_evidence, original,
            mask, private_output):
    """Review-pinned private preparation; no post-generation review inferred."""
    # All paths are flat basenames within a pre-existing private POSIX root.
    for name in (approval, approval_evidence, original, mask, private_output):
        _name(name)
    if len({approval, approval_evidence, original, mask, private_output}) != 5:
        raise h.NasoFieldError("Private source names and output name must be distinct")
    with _root_fd(private_root) as fd:
        if _exists_at(fd, private_output):
            raise h.NasoFieldError("Private output must not exist")
        data = _private_read(fd, approval, MAX_APPROVAL, "view approval")
        _pin(data, approval_sha256, "view approval")
        app = _approval(data)
        evidence = _private_read(fd, approval_evidence, MAX_EVIDENCE, "selection review evidence")
        _pin(evidence, app["selection_review_evidence_sha256"], "selection review evidence")
        source = _private_read(fd, original, h.MAX_IMAGE_BYTES, "original")
        binary = _private_read(fd, mask, h.MAX_IMAGE_BYTES, "manual mask")
        _pin(source, app["original_sha256"], "original")
        _pin(binary, app["mask_sha256"], "manual mask")
        outputs, size, fish_count = _views(source, binary)
        receipt = {"schema": RECEIPT_SCHEMA, "rule": RULE, "asset_id": app["asset_id"],
                   "split": "test", "label_kind": app["label_kind"],
                   "approval_sha256": approval_sha256,
                   "selection_review_evidence_sha256": app["selection_review_evidence_sha256"],
                   "original_sha256": app["original_sha256"], "mask_sha256": app["mask_sha256"],
                   **{n.removesuffix(".png")+"_sha256": h._digest(raw) for n,raw in outputs.items()},
                   "oriented_width": size[0], "oriented_height": size[1],
                   "fish_mask_pixels": fish_count, "background_mask_pixels": size[0]*size[1]-fish_count,
                   "external_manual_mask_review_declared": True,
                   "output_view_review_completed": False, "model_eligible": False,
                   "scientific_validation": False, "release_authorized": False}
        _write_new_dir(fd, private_output, outputs, receipt)
    return {"status": "prepared_for_private_output_review", "view_count": 3,
            "output_view_review_completed": False, "model_eligible": False,
            "scientific_validation": False}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-root", type=Path, required=True)
    for key in ("approval", "approval-sha256", "approval-evidence", "original", "mask", "private-output"):
        parser.add_argument("--"+key, required=True)
    try:
        result = prepare(**vars(parser.parse_args(argv)))
    except (OSError, ValueError, RecursionError, OverflowError):
        parser.exit(2, "Naso F1 view preparation blocked: invalid private paths, approval, hashes, mask or output.\n")
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
