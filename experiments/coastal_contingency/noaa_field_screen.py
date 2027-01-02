"""Offline aggregate of the already acquired NOAA NODD count workbook.

Station strings are proxies, not certified independent capture events.
No media download, station names, annotation rows, or observer IDs in output.
"""
import argparse
import hashlib
import io
import json
import math
from pathlib import Path

WORKBOOK_SHA = '3b5033e09b91bd35663565807ac4cf7ed4a963b1368ec53cec83b205420ccc97'
LABEL_SHA = '065c6fd100fda35a441e2152f7e1747a3b369f0c10ebca84895f959493e7c3b4'
# Same eleven fixed candidates as COASTAL_CONTINGENCY_METADATA_20270102.json.
NAMES = ('Caranx crysos', 'Caranx hippos', 'Caranx latus',
         'Lutjanus alexandrei', 'Lutjanus analis', 'Lutjanus jocu',
         'Lutjanus synagris', 'Lutjanus vivanus',
         'Scomberomorus brasiliensis', 'Scomberomorus cavalla', 'Scomberomorus regalis')
HEADER = ('source_file', 'classification', 'station_name', 'count')


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def summarize(rows, labels, names=NAMES):
    labels = set(labels)
    selected = {}
    for name in names:
        prefix = name.replace(' ', '').upper() + '-'
        hits = [label for label in labels if label.startswith(prefix)]
        if len(hits) > 1:
            raise ValueError('Ambiguous exact class label')
        selected[name] = hits[0] if hits else None
    records = {name: [0, set(), set()] for name in names}
    lookup = {label: name for name, label in selected.items() if label is not None}
    rows = iter(rows)
    if tuple(next(rows, ()))[:4] != HEADER:
        raise ValueError('Unexpected tracking workbook header')
    seen, populated = set(), 0
    for row in rows:
        if not row or all(v is None for v in row):
            continue
        if len(row) < 4:
            raise ValueError('Incomplete tracking row')
        f, label, station, n = row[:4]
        if not isinstance(f, str) or not f or not isinstance(label, str) or not label:
            raise ValueError('Invalid file or class')
        if isinstance(n, bool) or not isinstance(n, (int, float)) or not math.isfinite(n) or n < 0 or n != int(n):
            raise ValueError('Invalid annotation count')
        if (f, label) in seen:
            raise ValueError('Duplicate file/class tracking row')
        seen.add((f, label))
        populated += 1
        if label in lookup and n:
            if station is None or station == '':
                raise ValueError('Missing station proxy')
            count, files, stations = records[lookup[label]]
            records[lookup[label]][0] = count + int(n)
            files.add(f)
            stations.add(str(station))
    return {
        'populated_tracking_rows': populated,
        'candidates': {
            name: {'exact_label': selected[name], 'annotations': count,
                   'files': len(files), 'station_field_proxies': len(stations)}
            for name, (count, files, stations) in records.items()
        },
        'brazilian_groups_verified': 0, 'independence_certified': False,
        'pixels_inspected_for_candidates': False,
        'training_performed': False, 'scientific_validation': False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('workbook', type=Path)
    parser.add_argument('vocabulary', type=Path)
    args = parser.parse_args()
    raw, vocab = args.workbook.read_bytes(), args.vocabulary.read_bytes()
    if digest(raw) != WORKBOOK_SHA or digest(vocab) != LABEL_SHA:
        raise ValueError('Original snapshot differs')
    import openpyxl  # optional local audit dependency only
    wb = openpyxl.load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
    try:
        result = summarize(wb['Counts by File'].values, vocab.decode('utf-8-sig').splitlines())
    finally:
        wb.close()
    result.update(workbook_sha256=WORKBOOK_SHA, vocabulary_sha256=LABEL_SHA,
                  scope='external Gulf of Mexico source; metadata-only contingency, not a new pilot')
    print(json.dumps(result, sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
