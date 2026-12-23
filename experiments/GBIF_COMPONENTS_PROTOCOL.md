# Joint location/device grouping: predeclared diagnostic

Re-use the pinned La Esperanza version 8 metadata archive from
[the prior interoperability study](GBIF_CAMTRAP_PROTOCOL.md).
No images, labels for model assignment, or media URLs are accessed.

Treat deployments as graph vertices. Connect deployments sharing a
nonmissing locationID or a nonmissing cameraID, with separate namespaces.
The transitive components are the minimal indivisible groups if both
recorded identity types must be disjoint. Do not infer physical identity,
map GPS coordinates, fill missing IDs, or link by species. Compare
the standalone component summary and the two prior fixed illustrative
split plans (deployment-key and location-key, unchanged SHA ordering).
Record component counts, largest support (deployments/media/images),
missing identity coverage, and cross-split component counts and support.
Report the maximum fraction of images in a component as a lower bound
on the largest partition's fraction when all images must be retained.
It is not a bound on achievable model accuracy or evidence of a valid
three-way plan. No new split will be optimized or proposed using this data.

Independently recompute connected components using a bipartite identity
graph traversal, rather than Finder's deployment union-find algorithm,
and compare aggregate results. No row IDs, graph mappings, assignments,
coordinates, media references or source tables are published.
