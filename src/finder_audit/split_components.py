"""Aggregate diagnostics for whole-deployment split constraints.

Connected components are a necessary grouping if both recorded location
and device identities must be disjoint. They are not physical identity
resolution, a split optimizer or a guarantee of statistical independence.
"""
from collections import Counter, defaultdict


def summarize_components(deployments, media, assignments=None):
    """Count components without returning identifiers or inferred assignments."""
    parent = {key: key for key in deployments}
    size = dict.fromkeys(parent, 1)

    def root(key):
        while parent[key] != key:
            parent[key] = parent[parent[key]]
            key = parent[key]
        return key

    def union(a, b):
        a, b = root(a), root(b)
        if a == b:
            return
        if size[a] < size[b]:
            a, b = b, a
        parent[b] = a
        size[a] += size[b]

    first = {}
    incomplete = set()
    for key, row in deployments.items():
        for field in ("locationID", "cameraID"):
            value = row[field]
            if not value:
                incomplete.add(key)
                continue
            # A location and camera with the same string are separate namespaces.
            previous = first.setdefault((field, value), key)
            union(key, previous)

    roots = {key: root(key) for key in deployments}
    counts = Counter(roots.values())
    incomplete_roots = {roots[key] for key in incomplete}
    media_counts = Counter()
    image_counts = Counter()
    for row in media.values():
        component = roots[row["deploymentID"]]
        media_counts[component] += 1
        if row["fileMediatype"].startswith("image/"):
            image_counts[component] += 1

    split_diagnostic = None
    if assignments is not None:
        partitions = defaultdict(set)
        for key, component in roots.items():
            partitions[component].add(assignments[key]["split"])
        crossing = {component for component, splits in partitions.items() if len(splits) > 1}
        split_diagnostic = {
            "cross_split_components": len(crossing),
            "deployments_in_cross_split_components": sum(counts[k] for k in crossing),
            "media_in_cross_split_components": sum(media_counts[k] for k in crossing),
            "images_in_cross_split_components": sum(image_counts[k] for k in crossing),
        }

    def maximum_share(component_counts):
        total = sum(component_counts.values())
        return max(component_counts.values(), default=0) / total if total else None

    return {
        "link_fields": ["locationID", "cameraID"],
        "component_count": len(counts),
        "components_with_media": len(media_counts),
        "components_with_images": len(image_counts),
        "largest_component_deployments": max(counts.values(), default=0),
        "largest_component_media": max(media_counts.values(), default=0),
        "largest_component_images": max(image_counts.values(), default=0),
        "largest_component_media_fraction": maximum_share(media_counts),
        "largest_component_image_fraction": maximum_share(image_counts),
        "deployments_missing_location_or_device_id": len(incomplete),
        "components_with_incomplete_identity": len(incomplete_roots),
        "media_in_components_with_incomplete_identity": sum(media_counts[k] for k in incomplete_roots),
        "images_in_components_with_incomplete_identity": sum(image_counts[k] for k in incomplete_roots),
        "split_plan": split_diagnostic,
    }
