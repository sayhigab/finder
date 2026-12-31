"""Find extra JATS figure leads via body paragraphs, not caption taxon labels.

The name and figure reference merely co-occur in a paragraph. No inference
that the name identifies any fish, image, panel, or specimen is made.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

from experiments.acanthurus_pmc_caption_screen import (
    MAX_ARTICLES, MAX_XML, PERMISSIVE_METADATA, flat, local,
)

EXCLUDED = {'fig', 'fig-group', 'table-wrap', 'caption', 'ref-list',
            'supplementary-material', 'footnote', 'fn', 'boxed-text'}


def patterns(genus, epithets):
    if not re.fullmatch(r'[A-Z][a-z]+', genus) or not 1 <= len(epithets) <= 50:
        raise ValueError('Expected a single scientific genus and 1–50 epithets')
    if len(set(epithets)) != len(epithets) or any(not re.fullmatch(r'[a-z]+(?:-[a-z]+)?', s) for s in epithets):
        raise ValueError('Invalid or repeated epithet')
    return {s: re.compile(r'\b(?:' + genus + '|' + genus[0] + r'\.)\s+' + s + r'\b', re.I)
            for s in sorted(epithets)}


def body_paragraphs(node):
    """Do not mistake nested figure/table captions for ordinary body prose."""
    if local(node.tag) in EXCLUDED:
        return
    if local(node.tag) == 'p':
        # A mixed paragraph with an embedded table, figure or nested paragraph
        # cannot reliably be flattened as prose. Fail closed for that paragraph.
        if not any(local(x.tag) in EXCLUDED | {'p'} for x in node.iter() if x is not node):
            yield node
        return
    for child in node:
        yield from body_paragraphs(child)


def figure_leads(raw, genus, epithets):
    if not 0 < len(raw) <= MAX_XML:
        raise ValueError('XML size outside limits')
    root = ET.fromstring(raw)
    if local(root.tag) != 'article':
        raise ValueError('Expected JATS article')
    names = patterns(genus, epithets)
    figures = {}
    ambiguous = set()
    for f in root.iter():
        if local(f.tag) != 'fig' or not f.get('id'):
            continue
        rid = f.get('id')
        if rid in figures:
            ambiguous.add(rid)
        figures[rid] = f
    leads = {}
    for b in root:
        if local(b.tag) != 'body':
            continue
        for p in body_paragraphs(b):
            content = flat(p)
            hits = [s for s, pattern in names.items() if pattern.search(content)]
            if not hits:
                continue
            refs = {rid for x in p.iter() if local(x.tag) == 'xref' and x.get('ref-type') == 'fig'
                    for rid in x.get('rid', '').split()}
            for rid in sorted(refs & figures.keys() - ambiguous):
                f = figures[rid]
                caption = ' '.join(flat(x) for x in f if local(x.tag) == 'caption')
                # Keep this wave disjoint from direct caption matching.
                if any(pattern.search(caption) for pattern in names.values()):
                    continue
                lead = leads.setdefault(rid, {'figure_id': rid, 'paragraph_sha256': set(),
                    'paragraph_name_hits': set(), 'caption_sha256': hashlib.sha256(caption.encode()).hexdigest(),
                    'graphics': [v for g in f.iter() if local(g.tag) == 'graphic'
                                 for k, v in g.attrib.items() if local(k) == 'href'],
                    'label_inferred': False, 'photo_verified': False, 'figure_rights_verified': False,
                    'independence_certified': False})
                lead['paragraph_name_hits'].update(hits)
                lead['paragraph_sha256'].add(hashlib.sha256(content.encode()).hexdigest())
    rows = []
    for rid, lead in sorted(leads.items()):
        lead['paragraph_name_hits'] = sorted(lead['paragraph_name_hits'])
        lead['paragraph_sha256'] = sorted(lead['paragraph_sha256'])
        rows.append(lead)
    return rows


def screen(metadata, xml_dir, genus, epithets):
    patterns(genus, epithets)
    if not isinstance(metadata, dict) or len(metadata) > MAX_ARTICLES:
        raise ValueError('Invalid bounded article manifest')
    counts = Counter()
    articles = []
    for key, row in sorted(metadata.items()):
        if not re.fullmatch(r'PMC[0-9]+', key) or key != row.get('pmcid'):
            raise ValueError('Invalid PMCID')
        counts['articles'] += 1
        if tuple(sorted(set(row.get('licenses', [])))) not in PERMISSIVE_METADATA:
            counts['metadata_license_excluded'] += 1
            continue
        try:
            with (Path(xml_dir) / (key + '.xml')).open('rb') as f:
                raw = f.read(MAX_XML + 1)
            leads = figure_leads(raw, genus, epithets)
        except (OSError, ET.ParseError, ValueError):
            counts['xml_unavailable_or_invalid'] += 1
            continue
        counts['xml_screened'] += 1
        if leads:
            counts['articles_with_context_leads'] += 1
            counts['context_leads'] += len(leads)
            articles.append({'pmcid': key, 'doi': row.get('doi'),
                             'xml_sha256': hashlib.sha256(raw).hexdigest(), 'leads': leads})
    return {'schema': 'finder-pmc-figure-xref-screen-v1', 'genus': genus, 'epithets': sorted(epithets),
            'counts': dict(counts), 'articles': articles, 'photo_verified': False,
            'rights_certified': False, 'scientific_validation': False, 'training_performed': False}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--metadata', required=True, type=Path)
    ap.add_argument('--xml-dir', required=True, type=Path)
    ap.add_argument('--genus', required=True)
    ap.add_argument('--epithet', required=True, action='append')
    ap.add_argument('--output', required=True, type=Path)
    a = ap.parse_args()
    result = screen(json.loads(a.metadata.read_text(encoding='utf-8')), a.xml_dir, a.genus, a.epithet)
    with a.output.open('x', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
        f.write('\n')
    print(json.dumps(result['counts'], sort_keys=True))


if __name__ == '__main__':
    main()
