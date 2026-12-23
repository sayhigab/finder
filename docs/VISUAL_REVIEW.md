# Review candidates visually (offline)

Finder's scans produce an ordinal-based queue for review, not proof of
duplication. Instead of manually opening every original image, use the
optional local review page to compare the corresponding thumbnails,
record decisions and download a complete CSV.

## 1. Generate a scan

```sh
python -m pip install -e ".[demo]"
finder-audit scan --manifest runs/my-dataset/manifest.csv --output runs/scan
```

Or use [scan-geometry](GEOMETRY.md) with the optional geometry extra.
Use a fresh scan from this version of Finder: visual review requires
a finished scan with the ordered source-image byte digest. Older
scans remain valid for CSV review; rerun them only to use visual review.

## 2. Create your private HTML page

```sh
finder-audit visual-review --run runs/scan --manifest runs/my-dataset/manifest.csv --include-images --output runs/visual
```

Open `runs/visual/visual_review.html` in your browser. No server,
account or internet connection is needed. For each candidate inspect
both images and select Duplicate, Distinct, Uncertain, or Not reviewed.
Thumbnails are limited to 480 pixels, use raw orientation and show the
original pixels rather than the geometry exclusion mask. To inspect
full resolution, locate the sample ordinal in the manifest (first data
row is sample 1, excluding the CSV header).

Click **Download complete review CSV**. It contains every scan
candidate, including those outside the displayed page, with original
measurements unchanged. The page does not write back to Finder or
automatically save decisions. Keep the downloaded file before closing.

## 3. Continue another batch

The default page shows 50 candidates. Use `--limit` (1–100) and
zero-based `--offset` for the next batch. For example, after reviewing
the first 50, move the downloaded CSV to a local folder, then run:

```sh
finder-audit visual-review --run runs/scan --manifest runs/my-dataset/manifest.csv --include-images --offset 50 --limit 50 --previous-review runs/my-decisions.csv --output runs/visual-next
```

All prior decisions and notes are preserved; notes already present in
the CSV are not edited by this page. Download the complete updated
CSV from each batch. Queues over 5,000 candidates, input files above
16 MiB, pages above 40 MiB or images above 40 million pixels are
rejected by this optional tool. Reduce the page size or use the
original CSV for larger queues. No candidates are silently discarded.

## 4. Validate your decisions

```sh
finder-audit review --scan runs/scan/scan.json --review runs/my-decisions.csv --output runs/review-summary
```

The verifier checks every candidate identity and measurement and
reports how many are duplicate, distinct, uncertain or not reviewed.
No image is moved, modified or deleted.

## Privacy and integrity

The explicit `--include-images` flag is required: **the HTML embeds
image content** and can reveal wildlife locations, dates, private
scenes and previously supplied review notes. Keep it local. Do not
commit, upload or share it casually. Generated JPEG thumbnails omit
the original filename and metadata; visible text in the image remains.
CSV notes are free text and should be imported as text, not formulas.
The page has no external scripts, resources or network communication.

The scan records a digest of the ordered source file bytes before/after
scanning. The visual page checks the original scan artifact, manifest
bytes and image-byte digest before rendering and again checks data
after rendering. It refuses old scans without a digest and changed
files. These are local integrity checks, not signatures, locks or
proof of data lineage; do not modify inputs during a scan or review.
The original JSON and CSV remain the authoritative machine-readable
records. An incomplete search is explicitly indicated. A review
decision does not establish absence of leakage or scientific ground truth.

The workflow was checked with the 53-candidate Nkhotakota geometry
queue on offline Chromium at desktop (1280 px) and mobile (390 px):
both rendered thumbnails, allowed two temporary test decisions,
downloaded all 53 rows and passed the existing review verifier.
Those selections were workflow tests, not adjudicated wildlife data.
