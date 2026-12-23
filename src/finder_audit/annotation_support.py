"""Aggregate declared category support by observation unit.

No label propagation, category names, individual support maps or image
ground-truth claims. Sequences and locations are the source's declared IDs.
"""
from collections import Counter, defaultdict
from statistics import median


def _summary(image_sets, sequences, locations):
    # Count each (unit, category) once, not each annotation row.
    image_support, sequence_support, location_support = defaultdict(set), defaultdict(set), defaultdict(set)
    for image, categories in image_sets.items():
        for category in categories:
            image_support[category].add(image)
            seq, loc = sequences[image], locations[image]
            if seq is not None:
                sequence_support[category].add(seq)
            if loc is not None:
                location_support[category].add(loc)

    def describe(index):
        support = [len(index.get(category, ())) for category in image_support]
        return {
            "category_unit_pairs": sum(support),
            "categories_without_known_unit": support.count(0),
            "categories_with_one_unit": support.count(1),
            "min_units_per_category": min(support, default=None),
            "median_units_per_category": median(support) if support else None,
            "max_units_per_category": max(support, default=None),
        }

    return {
        "categories": len(image_support),
        "annotated_image_records": len(image_sets),
        "image_record_support": describe(image_support),
        "declared_sequence_support": describe(sequence_support),
        "declared_location_support": describe(location_support),
    }


def summarize_annotation_support(scoped_labels, sequences, locations, assignments=None):
    """Summarize all declared labels and each scope independently."""
    scopes = ("image", "sequence", "unspecified")
    by_scope = {scope: defaultdict(set) for scope in scopes}
    all_labels = defaultdict(set)
    for image, scope, category in scoped_labels:
        by_scope[scope][image].add(category)
        all_labels[image].add(category)
    by_scope = {"all_declared": all_labels, **by_scope}
    support = {scope: _summary(mapping, sequences, locations) for scope, mapping in by_scope.items()}
    # Compare category sets only among images carrying explicit sequence
    # labels. Do not require equality with explicit image-level labels.
    seq_sets = defaultdict(set)
    seq_images = Counter()
    for image, labels in by_scope["sequence"].items():
        key = sequences[image]
        if key is not None:
            seq_sets[key].add(frozenset(labels))
            seq_images[key] += 1
    result = {
        "support_by_annotation_scope": support,
        "records_with_sequence_labels_but_no_sequence_id": sum(
            sequences[k] is None for k in by_scope["sequence"]),
        "sequences_with_explicit_sequence_labels": len(seq_sets),
        "sequences_with_sequence_labels_on_multiple_records": sum(v > 1 for v in seq_images.values()),
        "sequences_with_different_sequence_label_sets_across_labeled_records": sum(
            len(v)>1 for v in seq_sets.values()),
        "split_coverage": None,
    }
    if assignments is not None:
        splits = ("train", "validation", "test")
        coverage = {}
        for scope, mapping in by_scope.items():
            grouped = {s: {} for s in splits}
            for image, labels in mapping.items():
                grouped[assignments[image]][image] = labels
            category_ids = {s: set().union(*v.values()) if v else set() for s,v in grouped.items()}
            coverage[scope] = {
                split: {
                    **_summary(grouped[split], sequences, locations),
                    "categories_absent_from_train_in_same_scope": len(category_ids[split]-category_ids["train"])
                } for split in splits
            }
        result["split_coverage"] = coverage
    return result
