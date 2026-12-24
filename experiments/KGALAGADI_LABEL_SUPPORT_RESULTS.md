# Kgalagadi: label coverage before fixed future testing

[Locked protocol](KGALAGADI_LABEL_SUPPORT_PROTOCOL.md) ·
[Aggregate metrics](KGALAGADI_LABEL_SUPPORT_METRICS.json) ·
[Original chronology](KGALAGADI_CHRONOLOGY_RESULTS.md)

A fixed 24-hour buffer leaves training events in every one of 20 declared
clock domains. That does **not** mean that every source class in the future
test set is represented in training. Of 3,611 source events, 879 had one
consistent non-empty, non-human category under the predeclared rule.
2,717 were excluded as empty/human categories and 15 had conflicting
categories. The fixed test set still contains 730 events: 173 with a
retained source label and 557 blank for this task. No source label was
inferred. Source category IDs can represent broad taxa, not only species.

| Gap | Known training events | Test labels absent globally | Known test events without global support | Known test events without same-domain support |
|---:|---:|---:|---:|---:|
| 0 s | 706 | 3 | 3 | 24 |
| 60 s | 706 | 3 | 3 | 24 |
| 10 min | 702 | 3 | 3 | 24 |
| 1 h | 674 | 3 | 3 | 24 |
| 24 h | 657 | 3 | 3 | 24 |

There are 17 known test labels; three are absent from the entire
hypothetically retained training pool even at gap zero. 24 of the 173
known test events (13.9%) lack same-domain label support. Increasing
the buffer to 24 hours sacrifices 49 known training events but does not
change the counts of supported test events. The comparison includes only
explicitly recorded source labels; it proves neither biological
independence nor model accuracy. All 348,426 comparable train–test
margins were checked independently, without using the earliest-start
reduction for the reference result.

**Pilot decision:** only one domain satisfies the predeclared minimum
for two eligible labels. No label pair qualifies in at least two domains.
Do not train the planned controlled pilot on this cohort or lower the
threshold after seeing these results. A larger independently selected
metadata source is needed. No photographs, event IDs, category IDs,
clock values, or location keys were distributed.

## Reproduce

Use the same pinned source archive and fixed-window CSV generated in the
[chronology study](KGALAGADI_CHRONOLOGY_RESULTS.md).

```sh
python experiments/kgalagadi_label_support.py --archive runs/kgalagadi/source.zip --plan runs/kgalagadi/plan/fixed-window.csv --output runs/kgalagadi/labels
finder-audit event-chronology --metadata runs/kgalagadi/plan/fixed-window.csv --labels runs/kgalagadi/labels/labels.csv --gap-seconds 0 --gap-seconds 60 --gap-seconds 600 --gap-seconds 3600 --gap-seconds 86400 --output runs/kgalagadi/label-audit --report-locale pt-BR
```

The generated labels CSV is private local input; only aggregate output is
intended for publication.
