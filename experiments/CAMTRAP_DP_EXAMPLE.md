# Camtrap DP 1.0.2 official example: metadata-only validation

The four metadata files from the
[TDWG tagged example](https://github.com/tdwg/camtrap-dp/tree/1.0.2/example)
were downloaded locally and checked using Finder's
[limited preflight](../docs/CAMTRAP_DP.md). The example descriptor declares
CC0-1.0 for data and CC BY 4.0 for media; no media was fetched, redistributed
or evaluated. No location, individual, capture date, scientific name or
media URL is published here.

| Check | Count |
|---|---:|
| Deployments | 4 |
| Declared location IDs / camera device IDs | 4 / 4 |
| Images | 423 |
| Images marked public / nonpublic | 363 / 60 |
| Observations (media / event level) | 513 / 36 |
| Distinct declared event IDs | 34 |
| Images with multiple observations linked directly | 60 |
| Rows with valid normalized box / missing box | 20 / 529 |
| Conservative public single-animal-box event candidates | 20 |
| Media outside deployment / media observations outside event | 0 / 0 |

The scientific utility is readiness assessment: most media observations lack
boxes, so a masking audit cannot be fabricated from them. The 20 candidates
still require rights, labels, actual image dimensions and boxes to be
reviewed before use. No classifier was evaluated.

As a separate **artificial split-plan test**, the four deployments were
sorted by ID and assigned whole to train/train/validation/test. This yielded
300/63/60 images, with zero cross-partition declared location IDs, camera
device IDs, exact file reference strings and reused event IDs. The plan is
not an official split or a proposed scientific benchmark; individual IDs
and assignments remain local. Without a plan the split result is null.

Source SHA-256 values (the same files were verified unchanged after the run):

| File | SHA-256 |
|---|---|
| datapackage.json | `f619c8311796a0a26b6d46f911c9a4a8a17bf30e4f97485f6bc4fe91296139ab` |
| deployments.csv | `96084baa2eaac9221780ebd0fc096c23a1317b354931b71be0335280e4bcec7b` |
| media.csv | `910596bb60af429fc955f17401ce98b915e9c8e72e491c1e715f3b51cfc6bbce` |
| observations.csv | `845cfb09da01f3e60139b1c5b31088318ff17b7f4bafcc913bd7cd63f01289ca` |

Reproduce by placing those four exact tagged files under an ignored local
directory (e.g. `runs/package`) and running the documented CLI. This is not
a full conformance validation against the TDWG/Frictionless schemas.
Source: [Camtrap DP standard](https://camtrap-dp.tdwg.org/) and its
[1.0.2 example](https://github.com/tdwg/camtrap-dp/tree/1.0.2/example).
