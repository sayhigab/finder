"""Reproduce a metadata-only pre-acquisition screen on pinned bank16."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from finder_audit import source_photo_provenance_leads as p
from finder_audit import source_photo_registry as r

ARCHIVE = '258bb999a022bb0860f68565fadf6d66f504e452852476c652df9e65d36c5c60'
REG = '4723aacd06f41a7e114c11eeb9b1345fcff7f98c5affa6513225ab50f8bc50a6'
DOI = '10.1371/journal.pone.0118180.s001'
URL = 'https://journals.plos.org/plosone/article/file?type=supplementary&id=' + DOI


def run(archive):
    if sha256(archive.read_bytes()).hexdigest() != ARCHIVE:
        raise ValueError('Archive pin mismatch')
    with ZipFile(archive) as z:
        data = z.read('registry16.json')
    if sha256(data).hexdigest() != REG:
        raise ValueError('Registry pin mismatch')
    registry = json.loads(data)
    if registry['schema'] != r.REGISTRY or registry['usage'] != r.USAGE:
        raise ValueError('Unexpected registry')
    rows = registry['rows']
    selected = [x for x in rows if x['document_url'] == URL and x['document_page'] == 32]
    if len(rows) != 85 or len(selected) != 2:
        raise ValueError('Unexpected documentary cohort')

    def proposals(loc, page=32):
        # The two distinct original panels share a locator AND page.
        # The manifest has no photo digest; this is only preflight.
        return [dict(source_page='https://doi.org/' + DOI, asset_url=None,
                     document_url=loc, document_sha256=None, document_page=page)
                for _ in selected]

    def summarize(leads):
        p.validate_leads(dict(schema=p.SCHEMA, usage=r.USAGE, leads=leads))
        result = p.compare(rows, leads)
        return {k: result[k] for k in ('proposed_leads', 'shared_document_page_leads',
                                      'supplemental_doi_page_alias_leads',
                                      'leads_requiring_provenance_review', 'unmatched_by_this_screen')}

    # Literal exact source, actual resolver locator already cited by publication,
    # synthetic encoding variants, and counterexamples deliberately not fetched.
    results = {
        'original_publisher_locator': summarize(proposals(URL)),
        'published_supplement_doi_locator': summarize(proposals('https://doi.org/' + DOI)),
        'synthetic_equivalent_forms': summarize(
            proposals('https://doi.org/' + DOI.replace('/', '%2F')) +
            proposals('https://journals.plos.org/plosone/article/file?id=' + DOI + '&type=supplementary')),
        'synthetic_distinct_or_ambiguous_forms': summarize(
            proposals('https://doi.org/' + DOI.removesuffix('.s001')) +
            proposals('https://doi.org/' + DOI.replace('.s001', '.s002')) +
            proposals('https://doi.org/' + DOI, page=33) +
            proposals(URL + '&download=1') +
            proposals('https://unrelated.invalid/' + DOI)),
    }
    docs = Counter((x['document_url'], x['document_page']) for x in rows if x['document_url'])
    if len(docs) != 20:
        raise ValueError('Document page count changed')
    return dict(schema='finder-supplement-locator-replay-v1', usage=r.USAGE,
                registry_rows=len(rows), distinct_document_pages=len(docs),
                known_panel_rows=len(selected), unique_known_panel_source_pages=1,
                metadata_only=True, bytes_verified=False, confirmed_duplicates=False,
                independence_certified=False, scientific_validation=False, model_eligible=False,
                results=results)


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('Usage: script bank16_metadata_archive')
    print(json.dumps(run(Path(sys.argv[1])), sort_keys=True, indent=2, allow_nan=False))
