"""Offline discovery of candidate scientific figure captions, never of labels.

Input is a deduplicated Europe PMC search manifest plus fullTextXML files
obtained separately from its public API. A name hit is not a photo, a taxon
verification, proof of figure rights, or an independent sample. No image
requests, training or automatic classification occur here.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

SPECIES = ('bahianus', 'chirurgus', 'coeruleus')
NAME = {s: re.compile(r'\b(?:Acanthurus|A\.)\s+' + s + r'\b', re.I) for s in SPECIES}
FULL = {s: re.compile(r'\bAcanthurus\s+' + s + r'\b', re.I) for s in SPECIES}
PERMISSIVE_METADATA = {('cc by',), ('cc0',)}
MAX_XML = 20 * 1024 * 1024
MAX_ARTICLES = 1000


def local(tag):
    return tag.rsplit('}', 1)[-1]


def flat(node):
    return ' '.join(''.join(node.itertext()).split())


def figure_candidates(raw):
    """Extract locators and name matches; intentionally no image eligibility."""
    if not 0 < len(raw) <= MAX_XML:
        raise ValueError('XML size outside limits')
    root = ET.fromstring(raw)
    if local(root.tag) != 'article':
        raise ValueError('Expected a JATS article')
    choices = []
    all_figures = 0
    for f in root.iter():
        if local(f.tag) != 'fig':
            continue
        all_figures += 1
        captions = [flat(x) for x in f if local(x.tag) == 'caption']
        content = ' '.join(captions)
        hits = [s for s in SPECIES if NAME[s].search(content)]
        if not hits:
            continue
        locators = []
        for g in f.iter():
            if local(g.tag) != 'graphic':
                continue
            href = next((v for k, v in g.attrib.items() if local(k) == 'href'), None)
            if href:
                locators.append(href)
        choices.append({'figure_id': f.get('id'), 'figure_ordinal': all_figures,
                        'species_name_hits': hits,
                        'full_binomial_hits': [s for s in hits if FULL[s].search(content)],
                        'graphics': locators,
                        'explicit_credit_or_permissions_node': any(local(x.tag) in ('attrib', 'permissions', 'license', 'copyright-statement') for x in f.iter()),
                        'caption_sha256': hashlib.sha256(content.encode('utf-8')).hexdigest(),
                        'photo_verified': False, 'figure_rights_verified': False,
                        'independence_certified': False})
    return all_figures, choices


def screen(metadata, xml_dir):
    if not isinstance(metadata, dict) or len(metadata) > MAX_ARTICLES:
        raise ValueError('Invalid article manifest')
    counts = Counter()
    articles = []
    for key, row in sorted(metadata.items()):
        if not re.fullmatch(r'PMC[0-9]+', key) or key != row.get('pmcid'):
            raise ValueError('Invalid PMCID')
        counts['articles'] += 1
        license_keys = tuple(sorted(set(row.get('licenses', []))))
        if license_keys not in PERMISSIVE_METADATA:
            counts['metadata_license_excluded'] += 1
            continue
        counts['metadata_license_candidate'] += 1
        path = Path(xml_dir) / (key + '.xml')
        try:
            with path.open('rb') as f:
                raw = f.read(MAX_XML + 1)
            n, hits = figure_candidates(raw)
        except (OSError, ValueError, ET.ParseError):
            counts['xml_unavailable_or_invalid'] += 1
            continue
        counts['xml_screened'] += 1
        counts['figures_screened'] += n
        counts['caption_candidates'] += len(hits)
        if hits:
            counts['articles_with_caption_candidates'] += 1
        articles.append({'pmcid': key, 'doi': row.get('doi'), 'xml_sha256': hashlib.sha256(raw).hexdigest(),
                         'figure_count': n, 'caption_candidates': hits})
    return {'schema': 'finder-pmc-caption-screen-v1', 'counts': dict(counts),
            'articles': articles, 'photo_verified': False, 'rights_certified': False,
            'scientific_validation': False, 'training_performed': False}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--metadata', required=True, type=Path)
    ap.add_argument('--xml-dir', required=True, type=Path)
    ap.add_argument('--output', required=True, type=Path)
    a = ap.parse_args()
    result = screen(json.loads(a.metadata.read_text(encoding='utf-8')), a.xml_dir)
    with a.output.open('x', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
        f.write('\n')
    print(json.dumps(result['counts'], sort_keys=True))


if __name__ == '__main__':
    main()
