# Stegastes rank-only freeze v2 (sealed split)

Offline only. This version supersedes the v2 draft, not the lost v1. The earlier 40 candidates remain exposure-uncertain and development-only. No scientific validation or image authorization follows from a freeze.

## Custody and sequence

Use three existing owner-only, non-nested absolute directories outside Git: input (ephemeral source metadata snapshot), development output, and sealed output. A custodian alone executes the freeze. Development readers receive only the 40-row development bundle and its independent pin. The sealed artifact includes full calibration/external candidate lists with deterministic alternatives before scoring, group assignments and all recent raw proxy reservations; it must never be exposed to development readers. Different directories under the same POSIX UID do not establish independent access. Use separate restricted custody/storage or encryption with a custodian-only key and a separate authorized account. Generic shared notes are not access-controlled custody; do not put real sealed data, snapshot privacy data or secret keys in them. Verify actual permissions and recovery before proceeding.

The four source snapshot envelopes are canonical JSON with exact query dictionaries and response rows, pinned by an independently prepared spec. The two recent Brazil queries must be complete (max 200); historical queries are explicitly bounded first 200. Input files may contain public raw observer IDs and precise coordinates; use ephemeral owner-only storage, retain only exact SHA-256 pins and the reduced outputs after successful recovery checks. No raw snapshots or coordinates need permanent backup. Country map is independently vetted country-level place IDs, never inferred from coordinate or observer. A 32-byte privately supplied HMAC key is required; key fingerprint only appears in bundles. The key must be protected in a separately recoverable custodian-controlled store, not in the development bundle.

Run:
```sh
python -m finder_audit.finder_stegastes_freeze_sealed freeze \
  --private-input /private/input --private-output /private/dev \
  --sealed-output /private/custodian-seal
```
The development file `development-freeze.json` contains 20+20 rows labeled `stegastes` and `other_pomacentridae`, SHA pins and aggregate counts only, not sealed locators/tokens. The sealed file `sealed-freeze.json` contains both held-back partitions and raw recent reservation HMACs (including rejected rows). Event = declared observer/date/coarse cell; cohort proxy = observer/coarse cell/month. Neither establishes a biological event or independent campaign. Rows of the same proxy with different labels are dependent, not independent observations. Candidate order is deterministic per event/label, independent of images/scores. Do not choose a favorable alternate after seeing predictions. All media eligibility/rights/identity review remains pending. Prior exposure of sealed candidates is not attested, including overlap with the lost old candidate universe; never report unseen or validated until separately resolved.

If freeze fails, local output may be partial; never treat partial writes as permission. New empty private dirs only for a corrected retry with identical pins. Persist the exact reduced bundles separately with independent SHA pins, spec, exact code/test revision, and key recovery receipt. Restore each from its durable provider into separate owner-only roots in another execution environment, then run:
```sh
python -m finder_audit.finder_stegastes_freeze_sealed verify-copy --private-copy /private/restored-dev --sha256 DEV_PIN
python -m finder_audit.finder_stegastes_freeze_sealed verify-sealed-copy --sealed-copy /private/restored-sealed --sha256 SEALED_PIN --development-selection-sha256 DEV_SELECTION_PIN
```
Only the custodian runs the second command; reports SHA verification status and counts, not URLs. Independently verify restored spec/key fingerprints and code revision. These commands check bytes, not remote durability, access enforcement, validity of source declarations, or authority to download. The original raw snapshot bytes may be discarded after reduced manifests/keys/spec are durably restored; later API requery is not equivalent to historical exact metadata.

Before any future development GET: resolve the cancelled authorization; verify private restored 40-row list with independent pin; verify each exact official photo asset and individual license/attribution/observation source, with explicit metadata evidence. Persist pre-GET journal for exact candidate, then bounded HEAD and GET under authorized scope, stop 403/429/denied or mismatch, no bypass, no substitutes. Write original and blinded derived image incrementally, preserve SHA/bytes/receipt and read back through durable recovery before considering the next candidate. Do not touch sealed candidates until the separately frozen gallery/calibration/test protocol and custodian permissions allow it. No GET, metadata acquisition, pixels or weights are part of this offline code.

The HMACs protect raw observer IDs and coordinates in the files; media-specific public URLs and attribution are intentionally preserved for provenance and may identify observations/creators. Maintain restricted handling and never publish the bundle. Public reporting is aggregate only.
