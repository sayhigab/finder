import json
import unittest
from experiments import bold_voucher_preflight as b

NAME='Acanthurus coeruleus'
ASSET='https://caos.boldsystems.org/example.jpg'

def row(process='P-1', marker='COI-5P', bin_uri='BOLD:AAA1234', **kwargs):
    return dict(processid=process, species=NAME, marker_code=marker, bin_uri=bin_uri,
                **{'country/ocean':'Brazil','nuc':'DO NOT OUTPUT','identifier_email':'PRIVATE'}, **kwargs)

def image(**kwargs):
    result={'processid':'P-1','identification':NAME,'country/ocean':'Brazil','object_id':'object-1',
            'image_url':ASSET,'meta':'Lateral','photographer':'Sample credit',
            'copyright':{'license':'CreativeCommons - Attribution','holder':'Sample holder','institution':'Sample institution'}}
    result.update(kwargs)
    return result

def gbif(**kwargs):
    result={'key':1,'species':NAME,'countryCode':'BR','occurrenceID':'P-1','media':[
        {'identifier':ASSET,'license':'http://creativecommons.org/licenses/by/4.0/','title':'P-1 Lateral'}]}
    result.update(kwargs)
    return result

class TestBoldVoucherPreflight(unittest.TestCase):
    def test_distinguish_process_documents_and_bins(self):
        out,ids=b.summarize_docs([row(),row(marker='12S'),row('P-2',bin_uri=None)],NAME,'BR')
        self.assertEqual(out['documents'],3);self.assertEqual(out['unique_processes'],2)
        self.assertEqual(out['marker_documents'],{'COI-5P':2,'12S':1})
        self.assertEqual(out['processes_by_bin'],{'BOLD:AAA1234':1}); self.assertEqual(out['processes_without_bin'],1)
        self.assertEqual(ids,{'P-1','P-2'});self.assertNotIn('PRIVATE',json.dumps(out));self.assertNotIn('DO NOT OUTPUT',json.dumps(out))
        conflicted,_=b.summarize_docs([row(),row(bin_uri='BOLD:BBB1234')],NAME,'BR')
        self.assertEqual(conflicted['processes_with_conflicting_bins'],1)

    def test_scope_and_invalid_bin_rejected(self):
        for item in ({**row(),'species':'Acanthurus tractus'}, {**row(),'country/ocean':'Cuba'},row(bin_uri='INVALID')):
            with self.subTest(item=item):
                with self.assertRaises(ValueError): b.summarize_docs([item],NAME,'BR')

    def test_exact_rights_credit_and_minimized_results(self):
        result=b.summarize_media([image()],{'P-1'},[gbif()],NAME,'BR')
        self.assertEqual(result['exact_asset_process_by4_pairs'],1)
        self.assertEqual(result['exact_pairs_with_nonconflicting_declared_credit'],1)
        self.assertEqual(result['orientations'],{'lateral':1})
        for forbidden in (ASSET,'Sample credit','Sample holder','P-1','object-1'):
            self.assertNotIn(forbidden,json.dumps(result))
        for update in ({'identifier':ASSET+'?size=2'},{'license':'CC BY'},{'title':'Other title'}):
            candidate=gbif();candidate['media'][0].update(update)
            self.assertEqual(b.summarize_media([image()],{'P-1'},[candidate],NAME,'BR')['exact_asset_process_by4_pairs'],0)
        candidate=gbif();candidate['media'][0]['creator']='Conflicting declared creator'
        out=b.summarize_media([image()],{'P-1'},[candidate],NAME,'BR')
        self.assertEqual(out['exact_asset_process_by4_pairs'],1);self.assertEqual(out['exact_pairs_with_nonconflicting_declared_credit'],0)
        self.assertEqual(b.summarize_media([image(copyright={'license':'CreativeCommons - Attribution-NonCommercial'})],{'P-1'},[gbif()],NAME,'BR')['exact_asset_process_by4_pairs'],0)
        self.assertEqual(b.summarize_media([image()],{'P-1'},[gbif(occurrenceID='Other')],NAME,'BR')['exact_asset_process_by4_pairs'],0)
        self.assertIsNone(b.summarize_media([image()],{'P-1'},None,NAME,'BR')['exact_asset_process_by4_pairs'])

    def test_image_mismatches_rejected(self):
        for items in ([image(),image()],[image(processid='Other')],[image(image_url='https://example.org/img')]):
            with self.assertRaises(ValueError): b.summarize_media(items,{'P-1'},[],NAME,'BR')

    def test_empty_source_is_not_api_failure(self):
        def read(url,params=None):
            if url.endswith('/summary'): return b'{}'
            if url==b.GBIF: return b'{"count":0,"results":[],"endOfRecords":true}'
            self.fail('Empty summary must not query images or documents')
        result=b.run_cell(read,NAME,5209188,'BR');self.assertEqual(result['unique_processes'],0);self.assertEqual(result['gbif_records'],0)
        with self.assertRaises(ValueError):
            b.run_cell(lambda *_: b'{"detail":"unavailable"}',NAME,5209188,'BR')
        def incomplete(url,params=None):
            if url.endswith('/summary'):return b'{"counts":{"specimens":1},"species":{"Acanthurus coeruleus":1}}'
            if url.endswith('/query'):return b'{"query_id":"PRIVATE-TOKEN"}'
            if '/documents/' in url:return b''
            self.fail('Incomplete documents must stop')
        with self.assertRaises(ValueError): b.run_cell(incomplete,NAME,5209188,'BR')

    def test_gbif_pagination_fails_closed(self):
        def read(url,params=None):return b'{"count":2,"results":[{"key":1}],"endOfRecords":true}'
        with self.assertRaises(ValueError): b.gbif_rows(read,5209188,'BR')
