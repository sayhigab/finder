import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from finder_audit import source_photo_provenance_leads as p
from finder_audit import source_photo_registry as r
from test_source_photo_crossbank import row


def direct(url):
    return dict(source_page='https://www.inaturalist.org/observations/123', asset_url=url,
                document_url=None, document_sha256=None, document_page=None)


def image(n, size='original'):
    return f'https://inaturalist-open-data.s3.amazonaws.com/photos/{n}/{size}.jpg'


def commons():
    a = row('a')
    a['source_page'] = 'https://commons.wikimedia.org/wiki/File:Some_photo.jpg'
    a['asset_url'] = 'https://upload.wikimedia.org/wikipedia/commons/1/12/Some_photo.jpg'
    return a


def snapshot(credit='<a href="https://www.inaturalist.org/photos/12345">Source</a>', ids=(12345,)):
    return {'query': {'pages': [{'title': 'File:Some photo.jpg',
            'imageinfo': [{'extmetadata': {'Credit': {'value': credit}}}],
            'extlinks': [{'url': f'https://www.inaturalist.org/photos/{i}'} for i in ids]}]}}


class LeadsTest(unittest.TestCase):
    def test_commons_cross_platform_before_photo_download(self):
        out = p.compare([commons()], [direct(image(12345))], snapshot())
        self.assertEqual(out['commons_declared_inat_mirror_leads'], 1)
        self.assertEqual(out['leads_requiring_provenance_review'], 1)
        self.assertEqual(out['identical_direct_asset_url_leads'], 0)
        self.assertFalse(out['confirmed_duplicates'])
        self.assertNotIn('12345', json.dumps(out))

    def test_no_filename_guess_or_ambiguous_credit(self):
        for data in [None, snapshot(ids=(12345, 56789)), snapshot(credit='no linked credit'),
                     snapshot(credit='<a href="https://evil.invalid/photos/12345">Source</a>')]:
            self.assertEqual(p.compare([commons()], [direct(image(12345))], data)['unmatched_by_this_screen'], 1)
        a = commons(); a['source_page'] = 'https://commons.wikimedia.org/wiki/File:imported_from_iNaturalist_photo_12345.jpg'
        self.assertEqual(p.compare([a], [direct(image(12345))])['unmatched_by_this_screen'], 1)

    def test_direct_resize_and_exact_document_page_are_leads_only(self):
        a = row('a'); a['asset_url'] = image(45678, 'medium')
        b = row('b'); b.update(asset_url=None,document_url='https://a.invalid/doc.pdf',document_sha256='e'*64,document_page=4,panel='old label')
        lead = dict(source_page='https://b.invalid/paper',asset_url=None,document_url='https://b.invalid/doc.pdf',document_sha256='e'*64,document_page=4)
        out = p.compare([a,b],[direct(image(45678)),lead,{**lead,'document_page':5}])
        self.assertEqual(out['direct_inat_photo_id_leads'],1)
        self.assertEqual(out['shared_document_page_leads'],1)
        self.assertEqual(out['unmatched_by_this_screen'],1)
        self.assertFalse(out['model_eligible'])

    def test_plos_supplement_alias_page_not_photo_identity(self):
        doi = '10.1371/journal.pone.0118180.s001'
        original = 'https://journals.plos.org/plosone/article/file?type=supplementary&id=' + doi
        a = row('a'); a.update(asset_url=None, document_url=original,
                               document_sha256='e'*64, document_page=32, panel='S.90')
        lead = dict(source_page='https://doi.org/' + doi, asset_url=None,
                    document_url='https://doi.org/' + doi, document_sha256=None, document_page=32)
        other = [
            lead,
            {**lead, 'document_url': 'https://dx.doi.org/' + doi.upper()},
            {**lead, 'document_url': 'https://doi.org/' + doi.replace('/', '%2F')},
            {**lead, 'document_url': original.replace('type=supplementary&id=', 'id=') + '&type=supplementary'},
            {**lead, 'document_url': original},
        ]
        result = p.compare([a], other)
        self.assertEqual(result['supplemental_doi_page_alias_leads'], 4)
        self.assertEqual(result['shared_document_page_leads'], 1)
        self.assertEqual(result['leads_requiring_provenance_review'], 5)
        self.assertFalse(result['confirmed_duplicates'])
        self.assertFalse(result['model_eligible'])
        # A reverse lookup is also supported; known bytes are not required.
        self.assertEqual(p.compare([{**a,'document_url':lead['document_url']}],
                                   [{**lead,'document_url':original}])['supplemental_doi_page_alias_leads'], 1)

    def test_plos_alias_rejects_other_documents_and_ambiguous_links(self):
        doi = '10.1371/journal.pone.0118180.s001'
        original = 'https://journals.plos.org/plosone/article/file?type=supplementary&id=' + doi
        a = row('a'); a.update(asset_url=None, document_url=original,
                               document_sha256='e'*64, document_page=32, panel='S.90')
        lead = dict(source_page='https://doi.org/' + doi, asset_url=None,
                    document_url='https://doi.org/' + doi, document_sha256=None, document_page=32)
        links = [
            'https://doi.org/' + doi.removesuffix('.s001'),
            'https://doi.org/' + doi.replace('.s001', '.s002'),
            'https://doi.org/' + doi + '?version=2',
            'https://doi.org/' + doi + '#page=32',
            'https://doi.org.evil.invalid/' + doi,
            'https://doi.org/' + doi.replace('/', '%252F'),
            original + '&id=' + doi,
            original + '&download=1',
            original.replace('type=supplementary', 'type=printable'),
            original.replace('/article/file?', '/article?'),
            original.replace('journals.plos.org', 'journals.plos.org.evil.invalid'),
            'https://unknown.invalid/' + doi,
        ]
        negatives = [{**lead, 'document_url': url} for url in links] + [
            {**lead, 'document_page': 31},
            {**lead, 'document_page': 33},
        ]
        out = p.compare([a], negatives)
        self.assertEqual(out['unmatched_by_this_screen'], len(negatives))
        self.assertFalse(out['independence_certified'])

    def test_cli_pins_fail_closed(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); inputs={'reference':dict(schema=r.REGISTRY,usage=r.USAGE,rows=[commons()],audit={}),
                'leads':dict(schema=p.SCHEMA,usage=r.USAGE,leads=[direct(image(12345))]),'commons':snapshot()}
            flags=['--private-root',td]
            for k,obj in inputs.items():
                raw=json.dumps(obj).encode(); path=root/(k+'.json');path.write_bytes(raw);path.chmod(0o600)
                flags.extend(['--'+k,path.name,'--'+k+'-sha256',r.h._digest(raw)])
            out=io.StringIO()
            with contextlib.redirect_stdout(out),contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(p.main(flags),0)
            self.assertEqual(json.loads(out.getvalue())['commons_declared_inat_mirror_leads'],1)
            with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(p.main([*flags[:-1],'0'*64]),2)
