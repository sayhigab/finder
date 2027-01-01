"""Screen proposed source locators before downloading any new photo bytes.

A shared source photo identifier or document page is a review lead, not
an exact digital-copy claim, license approval, or independent group. The
optional pinned Commons metadata must explicitly link the original iNat
photo in both Credit and external links; filenames are never evidence.
"""
import argparse
from collections import defaultdict
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
from urllib.parse import parse_qsl, unquote, urlsplit

from . import api_photo_intake as a
from . import source_photo_registry as r

SCHEMA = 'finder-source-photo-provenance-leads-v1'
FIELDS = ('source_page', 'asset_url', 'document_url', 'document_sha256', 'document_page')
PLOS_ONE_SUPPLEMENT = re.compile(r'10\.1371/journal\.pone\.[0-9]{7}\.s[0-9]{3}', re.ASCII | re.IGNORECASE)
PHOTO_PAGE = re.compile(r'https://(?:www\.)?inaturalist\.org/photos/([1-9][0-9]{0,18})/?')


def photo_id(value):
    parts = a.photo_parts(value)
    if parts:
        return parts[0]
    m = PHOTO_PAGE.fullmatch(value) if isinstance(value, str) else None
    return int(m[1]) if m and a.positive(int(m[1])) else None


def commons_title(value):
    if not r.https(value):
        return None
    u = urlsplit(value)
    if (u.netloc != 'commons.wikimedia.org' or not u.path.startswith('/wiki/File:')
            or u.query or u.fragment):
        return None
    return unquote(u.path.removeprefix('/wiki/')).replace('_', ' ')


def supplement_doi(value):
    """Recognize a PLOS ONE supplemental document locator, never a photo ID.

    Only a specific supplementary object is recognized: article landing
    pages, other publishers, storage URLs and extra query parameters are
    deliberately left to literal URL/digest matching.
    """
    if not r.https(value):
        return None
    u = urlsplit(value)
    if u.fragment:
        return None
    try:
        if u.netloc in ('doi.org', 'dx.doi.org') and not u.query:
            candidate = unquote(u.path.removeprefix('/'), errors='strict')
        elif (u.netloc == 'journals.plos.org' and u.path == '/plosone/article/file'):
            params = parse_qsl(u.query, strict_parsing=True, keep_blank_values=True,
                               errors='strict', max_num_fields=2)
            if len(params) != 2:
                return None
            query = dict(params)
            if set(query) != {'type', 'id'} or query['type'] != 'supplementary':
                return None
            candidate = query['id']
        else:
            return None
    except (UnicodeError, ValueError):
        return None
    return candidate.lower() if PLOS_ONE_SUPPLEMENT.fullmatch(candidate) else None


class Links(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.photo_ids = set()

    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            for name, value in attrs:
                if name == 'href' and (pid := photo_id(value)) is not None:
                    self.photo_ids.add(pid)


def commons_mirrors(reference, snapshot):
    """Return only unambiguous source-declared photo leads for known pages."""
    if snapshot is None:
        return {}
    pages = snapshot.get('query', {}).get('pages') if isinstance(snapshot, dict) else None
    if not isinstance(pages, list) or not 1 <= len(pages) <= r.MAX_ROWS:
        r.fail('Invalid bounded Commons metadata')
    known = {commons_title(row['source_page']) for row in reference} - {None}
    result, duplicate = {}, set()
    seen = set()
    for page in pages:
        if not isinstance(page, dict) or not isinstance(page.get('title'), str):
            r.fail('Invalid Commons page')
        title = page['title'].replace('_', ' ')
        if title not in known:
            continue
        if title in seen:
            duplicate.add(title)
        seen.add(title)
        info = page.get('imageinfo')
        links = page.get('extlinks')
        if page.get('missing') or page.get('invalid') or not isinstance(info, list) or len(info) != 1 or not isinstance(links, list):
            continue
        credit = info[0].get('extmetadata', {}).get('Credit', {}).get('value')
        if not isinstance(credit, str) or len(credit) > 100_000:
            continue
        ext = {p for link in links if isinstance(link, dict)
               if (p := photo_id(link.get('url', link.get('*')))) is not None}
        parser = Links(); parser.feed(credit); parser.close()
        if len(parser.photo_ids) == 1 and ext == parser.photo_ids:
            result[title] = next(iter(ext))
    return {k: v for k, v in result.items() if k not in duplicate}


def validate_leads(obj):
    r.keys(obj, ('schema', 'usage', 'leads'))
    rows = obj['leads']
    if obj['schema'] != SCHEMA or obj['usage'] != r.USAGE or not isinstance(rows, list) or not 1 <= len(rows) <= r.MAX_ROWS:
        r.fail('Invalid bounded lead manifest')
    for x in rows:
        r.keys(x, FIELDS)
        if not r.https(x['source_page']):
            r.fail('Invalid lead source')
        if x['asset_url'] is not None:
            if not r.https(x['asset_url']) or any(x[k] is not None for k in ('document_url', 'document_sha256', 'document_page')):
                r.fail('Direct lead must be exclusive')
        elif (not r.https(x['document_url']) or (x['document_sha256'] is not None and not r.h._sha(x['document_sha256']))
              or type(x['document_page']) is not int or x['document_page'] <= 0):
            r.fail('Document-page lead needs URL and page; digest optional')
    return rows


def compare(reference, leads, snapshot=None):
    mirrors = commons_mirrors(reference, snapshot)
    direct_urls, direct_ids, mirror_ids, page_urls, page_digests = set(), set(), set(), set(), set()
    supplement_pages = set()
    for row in reference:
        if row['asset_url'] is not None:
            direct_urls.add(row['asset_url'])
        for p in (photo_id(row['asset_url']), photo_id(row['source_page'])):
            if p is not None:
                direct_ids.add(p)
        if (p := mirrors.get(commons_title(row['source_page']))) is not None:
            mirror_ids.add(p)
        if row['document_url'] is not None:
            page_urls.add((row['document_url'], row['document_page']))
            page_digests.add((row['document_sha256'], row['document_page']))
            if (doi := supplement_doi(row['document_url'])) is not None:
                supplement_pages.add((doi, row['document_page']))
    result = dict(reference_rows=len(reference), proposed_leads=len(leads),
                  commons_reference_pages_with_declared_original=len(mirrors),
                  identical_direct_asset_url_leads=0, direct_inat_photo_id_leads=0,
                  commons_declared_inat_mirror_leads=0, shared_document_page_leads=0,
                  supplemental_doi_page_alias_leads=0,
                  leads_requiring_provenance_review=0, unmatched_by_this_screen=0)
    for lead in leads:
        ids = {photo_id(lead['asset_url']), photo_id(lead['source_page'])} - {None}
        url = lead['asset_url'] is not None and lead['asset_url'] in direct_urls
        direct = bool(ids & direct_ids)
        mirror = bool(ids & mirror_ids)
        page = lead['document_url'] is not None and ((lead['document_url'], lead['document_page']) in page_urls
                or (lead['document_sha256'] is not None and (lead['document_sha256'], lead['document_page']) in page_digests))
        doi = supplement_doi(lead['document_url'])
        alias = not page and doi is not None and (doi, lead['document_page']) in supplement_pages
        found = url or direct or mirror or page or alias
        for key, flag in [('identical_direct_asset_url_leads', url), ('direct_inat_photo_id_leads', direct),
                          ('commons_declared_inat_mirror_leads', mirror), ('shared_document_page_leads', page),
                          ('supplemental_doi_page_alias_leads', alias),
                          ('leads_requiring_provenance_review', found), ('unmatched_by_this_screen', not found)]:
            result[key] += bool(flag)
    return {'schema': SCHEMA, 'usage': r.USAGE, 'metadata_only': True, 'bytes_verified': False,
            'confirmed_duplicates': False, 'independence_certified': False, 'model_eligible': False, **result}


def read_pinned(fd, path, pin):
    raw = r.v._private_read(fd, path, r.MAX_JSON, 'source lead metadata')
    r.v._pin(raw, pin, 'source lead metadata')
    return r.h._json(raw, 'source lead metadata')


def run(args):
    if (args.commons is None) != (args.commons_sha256 is None):
        r.fail('Commons metadata requires independent pin')
    with r.v._root_fd(args.private_root) as fd:
        reference = r.read_input(fd, args.reference, args.reference_sha256, r.REGISTRY)['rows']
        leads = validate_leads(read_pinned(fd, args.leads, args.leads_sha256))
        snapshot = read_pinned(fd, args.commons, args.commons_sha256) if args.commons else None
    return compare(reference, leads, snapshot)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--private-root', type=Path, required=True)
    for field in ('reference', 'reference-sha256', 'leads', 'leads-sha256'):
        p.add_argument('--' + field, required=True)
    p.add_argument('--commons'); p.add_argument('--commons-sha256')
    try:
        out = run(p.parse_args(argv))
    except (r.h.NasoFieldError, ValueError, TypeError, OSError, ArithmeticError, RuntimeError, KeyError, AttributeError, Warning):
        print('Provenance lead screen blocked: invalid private paths, metadata or pins.', file=sys.stderr)
        return 2
    print(json.dumps(out, sort_keys=True, indent=2, allow_nan=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
