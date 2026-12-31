"""Synthetic cross-bank aliases and failure-closed manifest contract."""
import contextlib
import copy
import io
import json
import unittest
from pathlib import Path
import tempfile

from finder_audit import source_photo_crossbank as c
from finder_audit import source_photo_registry as r


def row(token, digest='a', uri='a'):
    return dict(record_id=token,file=token+'.png',sha256=digest*64,bytes=123,
                source_page='https://museum.invalid/s',asset_url='https://museum.invalid/'+uri,
                document_url=None,document_sha256=None,document_page=None,panel=None,
                photo_credit='private photographer',license='CC-BY-4.0',
                license_url='https://creativecommons.org/licenses/by/4.0/',
                license_evidence='fixture',rights_evidence_url='https://museum.invalid/s',
                rights_state='verified_declared',taxon=dict(name='Mugil liza',rank='species',
                reference='fixture',basis='museum_label'),modality='controlled_fresh',
                source_event='private event',voucher=None,capture_group=None,duplicate_group=None,reviews=[])


class CrossbankTest(unittest.TestCase):
    def test_exact_alias_with_distinct_declarations(self):
        a=row('a'); b=row('b',uri='b'); b['source_event']='different label'; b['taxon']['reference']='different citation'
        out=c.compare([a],[b])
        self.assertEqual(out['candidate_exact_digest_aliases'],1)
        self.assertEqual(out['candidate_locator_aliases'],0)
        self.assertEqual(out['candidate_source_event_label_disagreements'],1)
        self.assertEqual(out['candidate_taxon_disagreements'],0)
        self.assertEqual(out['candidate_requires_review'],1)
        self.assertFalse(out['independence_certified'])
        self.assertFalse(out['bytes_verified'])
        self.assertNotIn('private',json.dumps(out))

    def test_same_locator_changed_bytes_with_conflicts_and_unmatched(self):
        a=row('a'); b=row('b','b'); b['taxon']['name']='Mugil curema'; b['rights_state']='conflict'; b['modality']='landed'
        out=c.compare([a],[b,row('c','c','c')])
        for field in ('candidate_locator_aliases','candidate_locator_bytes_disagreements',
                      'candidate_taxon_disagreements','candidate_rights_disagreements',
                      'candidate_modality_disagreements','candidate_requires_review',
                      'candidate_unmatched_by_this_screen'):
            self.assertEqual(out[field],1,field)
        self.assertEqual(out['candidate_exact_digest_aliases'],0)
        self.assertFalse(out['model_eligible'])

    def test_count_rows_not_pairs_even_with_multiple_aliases(self):
        a=row('a'); b=copy.deepcopy(a); b['record_id']='other'
        out=c.compare([a,b],[row('c')]); self.assertEqual(out['candidate_requires_review'],1)
        self.assertEqual(out['candidate_exact_digest_aliases'],1)

    def test_cli_pins_and_no_pixel_reads_required(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); flags=[]
            for side, x in [('reference',row('a')),('candidate',row('b'))]:
                raw=json.dumps(dict(schema=r.REGISTRY,usage=r.USAGE,rows=[x],audit={})).encode()
                name=side+'.json'; p=root/name; p.write_bytes(raw);p.chmod(0o600)
                flags.extend(['--'+side+'-root',td,'--'+side,name,'--'+side+'-sha256',r.h._digest(raw)])
            output=io.StringIO(); err=io.StringIO()
            with contextlib.redirect_stdout(output),contextlib.redirect_stderr(err):
                self.assertEqual(c.main(flags),0,err.getvalue())
            self.assertEqual(json.loads(output.getvalue())['candidate_requires_review'],1)
            with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(c.main([*flags[:-1],'0'*64]),2)
