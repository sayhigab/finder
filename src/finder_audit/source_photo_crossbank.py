"""Screen pinned development registries for cross-bank aliases, before new media intake.

Metadata only: this detects declared exact digests and exact source locators.
It cannot verify bytes, visually detect near duplicates or establish independence.
No record IDs, hashes, URLs, or group identifiers are emitted.
"""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import sys

from . import source_photo_registry as r


def compare(reference, candidate):
    # Group HMACs may use different private keys in different banks: never
    # regard different group strings as evidence of distinct captures.
    by_digest, by_locator = defaultdict(list), defaultdict(list)
    for row in reference:
        by_digest[row['sha256']].append(row)
        by_locator[r.locator(row)].append(row)
    counts = dict(reference_rows=len(reference), candidate_rows=len(candidate),
                  candidate_exact_digest_aliases=0, candidate_locator_aliases=0,
                  candidate_locator_bytes_disagreements=0,
                  candidate_taxon_disagreements=0, candidate_rights_disagreements=0,
                  candidate_modality_disagreements=0,
                  candidate_source_event_label_disagreements=0,
                  candidate_requires_review=0, candidate_unmatched_by_this_screen=0)
    def rights(x):
        return (x['license'], x['license_url'], x['rights_state'])
    for row in candidate:
        same_digest = by_digest.get(row['sha256'], ())
        same_locator = by_locator.get(r.locator(row), ())
        counts['candidate_exact_digest_aliases'] += bool(same_digest)
        counts['candidate_locator_aliases'] += bool(same_locator)
        counts['candidate_locator_bytes_disagreements'] += any(
            x['sha256'] != row['sha256'] for x in same_locator)
        matches = [*same_digest, *same_locator]
        counts['candidate_taxon_disagreements'] += any(
            (x['taxon']['name'], x['taxon']['rank']) !=
            (row['taxon']['name'], row['taxon']['rank']) for x in matches)
        counts['candidate_rights_disagreements'] += any(rights(x) != rights(row) for x in matches)
        counts['candidate_modality_disagreements'] += any(x['modality'] != row['modality'] for x in matches)
        counts['candidate_source_event_label_disagreements'] += any(
            x['source_event'] != row['source_event'] for x in matches)
        counts['candidate_requires_review'] += bool(matches)
        counts['candidate_unmatched_by_this_screen'] += not matches
    return {'schema': 'finder-source-photo-crossbank-v1', 'usage': r.USAGE,
            'metadata_only': True, 'bytes_verified': False, 'independence_certified': False,
            'model_eligible': False, **counts}


def run(args):
    registries = []
    for side in ('reference', 'candidate'):
        with r.v._root_fd(getattr(args, side + '_root')) as fd:
            registries.append(r.read_input(fd, getattr(args, side), getattr(args, side + '_sha256'), r.REGISTRY))
    return compare(*(obj['rows'] for obj in registries))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for side in ('reference', 'candidate'):
        parser.add_argument('--' + side + '-root', type=Path, required=True)
        parser.add_argument('--' + side, required=True)
        parser.add_argument('--' + side + '-sha256', required=True)
    try:
        output = run(parser.parse_args(argv))
    except (r.h.NasoFieldError, ValueError, TypeError, OSError, ArithmeticError, RuntimeError, KeyError, Warning):
        print('Cross-bank screening blocked: invalid private paths, schema or pins.', file=sys.stderr)
        return 2
    print(json.dumps(output, sort_keys=True, indent=2, allow_nan=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
