"""Optional single-label support for a fixed future-window audit."""
from bisect import bisect_left
from collections import Counter
import csv
from io import StringIO
import hashlib
from pathlib import Path

from .event_temporal import MAX_BYTES, MAX_ROWS, _text


def read_labels(path):
    with Path(path).open("rb") as handle:
        raw = handle.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("Event labels exceed 64 MiB")
    reader = csv.DictReader(StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    if reader.fieldnames != ["event_id", "label"]:
        raise ValueError("Event labels require exact event_id,label columns")
    labels = {}
    for i, row in enumerate(reader, 1):
        if (i > MAX_ROWS or None in row or not _text(row["event_id"])
                or not _text(row["label"], empty=True) or row["event_id"] in labels):
            raise ValueError("Invalid or duplicate event label row")
        labels[row["event_id"]] = row["label"]
    return labels, hashlib.sha256(raw).hexdigest()


class LabelSupport:
    """Aggregate only; max eligible margin suffices for existence of support."""

    def __init__(self, gaps):
        self.gaps = sorted({0, *gaps})
        self.known_retained = [0] * len(self.gaps)
        self.local_support = [0] * len(self.gaps)
        self.global_margin = {}
        self.test_labels = Counter()
        self.known_test_unknown_clock = 0

    def add_test(self, label, clock):
        if label:
            self.test_labels[label] += 1
            self.known_test_unknown_clock += clock is None

    def add_domain(self, cutoff, earlier, after):
        # Earlier contains only the strictly earlier training pool.
        margins = sorted(cutoff - end for end, label in earlier if label)
        best = {}
        for end, label in earlier:
            if label:
                margin = cutoff - end
                best[label] = max(best.get(label, 0), margin)
                self.global_margin[label] = max(self.global_margin.get(label, 0), margin)
        test = Counter(label for _, _, label in after if label)
        # Sort the best margin once. Weight by test-event count.
        weighted = sorted((best.get(label, 0), count) for label, count in test.items())
        edges = [margin for margin, _ in weighted]
        prefix = [0]
        for _, count in weighted:
            prefix.append(prefix[-1] + count)
        from bisect import bisect_right
        for i, gap in enumerate(self.gaps):
            self.known_retained[i] += len(margins) - bisect_right(margins, gap)
            self.local_support[i] += prefix[-1] - prefix[bisect_right(edges, gap)]

    def summarize(self, gap_rows, total_test):
        known = sum(self.test_labels.values())
        # A sorted global label margin index, weighted by test-event support.
        margins = sorted(self.global_margin.values())
        test_margins = sorted(self.global_margin.get(label, 0) for label in self.test_labels)
        from bisect import bisect_right
        weighted = sorted((self.global_margin.get(label, 0), count)
                          for label, count in self.test_labels.items())
        edges = [margin for margin, _ in weighted]
        prefix = [0]
        for _, count in weighted:
            prefix.append(prefix[-1] + count)
        def globally_supported(gap):
            return known - prefix[bisect_right(edges, gap)]
        baseline_global = globally_supported(0)
        baseline_local = self.local_support[0]
        result = []
        for row in gap_rows:
            gap = row["gap_seconds"]
            i = bisect_left(self.gaps, gap)
            global_count = globally_supported(gap)
            local_count = self.local_support[i]
            result.append({
                "gap_seconds": gap,
                "known_retained_train_events": self.known_retained[i],
                "unknown_retained_train_events": row["retained_train_events"] - self.known_retained[i],
                "known_retained_train_labels": len(margins) - bisect_right(margins, gap),
                "known_test_labels_absent_globally": bisect_right(test_margins, gap),
                "known_test_events_without_label_globally": known - global_count,
                "known_test_events_without_label_same_domain": known - local_count,
                "known_test_events_losing_label_globally": baseline_global - global_count,
                "known_test_events_losing_label_same_domain": baseline_local - local_count,
            })
        return {
            "known_test_events": known,
            "unknown_test_events": total_test - known,
            "known_test_events_unknown_clock": self.known_test_unknown_clock,
            "known_test_labels": len(self.test_labels),
            "baseline_gap_seconds": 0,
            "gap_summary": result,
        }
