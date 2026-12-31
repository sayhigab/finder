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
