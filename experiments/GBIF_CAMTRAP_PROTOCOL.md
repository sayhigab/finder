# Independent publisher interoperability protocol

Use the version-8 [La Esperanza community camera-trap dataset](https://ipt.biodiversidad.co/sib/resource?r=fpva_fototrampeo&v=8)
published on 9 December 2026 by Junta de Acción Comunal Vereda Esperanza
with technical support from Instituto Humboldt. Data and media are CC BY-NC
4.0; this local research check does not redistribute the dataset. Download
the package descriptor and three tables from the [publisher archive](https://ipt.biodiversidad.co/sib/archive.do?r=fpva_fototrampeo&v=8).
No media URLs are accessed.

The existing preflight rejected the original descriptor because its
profile name is the GBIF 1.0 identifier rather than the TDWG 1.0.2
identifier. Compare the official referenced schema definitions
(type, format, constraints and other machine-readable field metadata)
for every field consumed by Finder, as well as primary and foreign keys.
A narrow identifier mapping is acceptable only for this common checked
subset; do not claim full profile or data-package equivalence.
Use original descriptor bytes, not a rewritten descriptor, for the
measured result. Preserve all existing local-file and image eligibility
gates.

The dataset is preflighted without an inferred split. For an additional
split-leakage demonstration, **before any overlap calculation**, specify
two artificial assignments:
- sort unique deployment IDs by SHA-256 of UTF-8 `42:deployment:<id>`,
  assign the first floor(60%) to train, next floor(20%) to validation
  and remainder to test;
- sort unique location IDs by SHA-256 of UTF-8 `42:location:<id>`, assign
  the same proportions by location key; each deployment follows its
  recorded key.

These are illustrative assignments, not the publisher's split, a model
experiment, a sampling protocol or proof of independence. No split
adjustment based on results. Report aggregate counts, location and
camera-device ID overlap, repeated media references and reused event
IDs. Do not publish plans, metadata row values, coordinate data or media.
Missing event IDs must not be imputed; nonpublic images must remain
ineligible even when boxes are valid.
