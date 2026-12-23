# Finder interface system

## Product intent

Finder is a local scientific audit utility, not a species-identification
model or a marketing dashboard. Its readers need to recognize when
model scores or dataset splits may be misleading, inspect the evidence,
and retain the original audit record. The primary reading path is:
what was evaluated, important limitations, direct comparisons, then
supporting details. Reviewers need to compare two unaltered thumbnails,
record a decision and export the complete private queue.

## Visual language

A quiet research notebook: pale green-neutral paper, dark forest ink,
restrained green accents, and amber only for caveats. Use a native serif
for editorial headings and native sans for data/controls, because
the entire artifact must work offline without font downloads. Values
use tabular numerals. Headings lead without pre-heading badges or large
decorative hero blocks. Model comparisons share a table on desktop and
a labeled compact layout on mobile. Keep tables and metrics flat rather
than nesting cards; related values share separators and spacing.

Shared tokens are in `src/finder_audit/design.py`. Four-unit spacing
steps (4, 8, 12, 16, 24, 32, 48 px), subtle borders, modest radii for
interactive surfaces, green focus links and amber caveats are deliberate.
The image comparison stage is neutral-dark so thumbnails remain legible.
Only the review-download button receives a solid accent fill.

## Behavior and accessibility

- Reports have no scripts, external resources or tracking. Re-rendering
  uses the verified original aggregate JSON, without inference.
- Review is explicitly private. Preserve the complete decision queue
  and original CSV semantics; no upload or deletion. Show the reviewed
  total, progress, download and a warning that changes are not autosaved.
- Never convey scientific support or risk by color alone. Show the
  actual count/value, units, missing state and caveat.
- Wide analytical tables scroll in their own region with a mobile
  instruction. Direct model comparison adapts to labeled rows on
  narrow screens so key values remain visible without scrolling.
- Maintain native focus, labels, keyboard operation, touch-sized
  actions, reduced-motion behavior, and English/PT-BR copy. Support
  content at 320 px through desktop widths.

## Quality evidence

The refinement followed the public
[Impeccable](https://github.com/pbakaus/impeccable/tree/3c761b60f7ef4c27c8254692b7138b63ff9a90df)
polish, layout, operate/read and craft-floor guidance. No upstream
runtime or skill code was added to Finder. The Impeccable detector
returned no warnings for the final three generated example pages.
Chromium offline checks at 320, 390, 768 and 1280 pixels verified
page containment, comparison links, focus, localized layouts, review
progress and CSV download. The six checked text/focus color combinations
had contrast ratios from 6.06:1 to 12.72:1; this is a targeted check,
not a full accessibility certification. The examples were the synthetic
classifier demo, real aggregate Snapshot Karoo metadata, and synthetic
candidate review; none is a new scientific benchmark.
