# Joint location/device grouping in Colombian camera-trap metadata

This is a follow-up on the **same** version-8 La Esperanza publisher archive,
not a new independent dataset. [Protocol](GBIF_COMPONENTS_PROTOCOL.md) and
[aggregate results](GBIF_COMPONENTS_METRICS.json). The original 21,396
media records are all declared nonpublic; no photos or classifier scores
were acquired or used.

The graph joins a deployment to other deployments sharing its location
or recorded device identity. For example, one camera moved from site A
to B links both sites, and replacing it at B links the replacement
device too. If both keys must be disjoint, the entire chain must remain
in one partition.

| Metadata diagnostic | Result |
|---|---:|
| Whole deployments | 82 |
| Declared locations / devices | 36 / 42 |
| Joint connected components with images | 20 |
| Largest deployment component | 31 deployments |
| Largest image component | 3,452 images (16.1%) |
| Deployments missing a location or device ID | 0 |

Both identity types are populated, but this does not validate them
against physical locations/cameras. Under the recorded links, any
partition that retains the entire 3,452-image component must account
for at least 16.1% of all images. The 20 nonempty components permit
three nonempty partitions by those two keys alone, but there is no
claim of class balance, event independence, complete identity resolution
or any optimized allocation.

Using the **unchanged** artificial splits from the original study:

| Assignment | Crossing joint components | Deployments in crossing components | Images in crossing components |
|---|---:|---:|---:|
| Deployment key | 12 | 71 | 18,824 (88.0%) |
| Location key | 1 | 31 | 3,452 (16.1%) |

The location-only split had zero location-ID overlap but two overlapping
camera-device keys. Those keys connect a single component containing 31
deployments; all 3,452 image records in it are in a group divided by
that split. These are **records belonging to crossing components**, not
a count of duplicate images or directly proven leakage. The diagnostic
adds impact and transitive grouping to the earlier overlap counts.

A separate graph traversal using typed identity vertices matched every
aggregate returned by the deployment union-find algorithm on this
archive and both fixed plans. No assignment changed after inspection.
Event IDs remain absent; shared source content and physical identity
errors can still invalidate independence. Use this field as a planning
diagnostic rather than treating zero crossing components as certification.

## Reproduce

Use the original pinned publisher archive as described in
[the previous study](GBIF_CAMTRAP_RESULTS.md).

```sh
python experiments/gbif_components.py --archive runs/colombia/v8.zip --work runs/colombia/components-private --output runs/colombia/components.json
```

The work directory must not exist already. It contains raw metadata
and two private split CSVs; keep it local. Only the aggregate JSON
is published here. No identifiers, graph membership or source images
are redistributed.
