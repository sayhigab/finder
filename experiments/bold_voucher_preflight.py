"""Bounded BOLD/GBIF metadata screen for historical Acanthurus voucher photos.

Outputs aggregate counts only. No media is fetched, no barcode sequences or
individual records are saved. Nominal taxon and BIN agreement are not validated
species labels. A per-media rights match is not training/test eligibility.
"""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import json
import re
import sys
from urllib.parse import quote, urlencode, urlsplit
from urllib.request import Request, urlopen

BOLD = 'https://portal.boldsystems.org/api/'
GBIF = 'https://api.gbif.org/v1/occurrence/search'
DATASET = '040c5662-da76-4782-a48e-cdea1892d14c'
SPECIES = {'Acanthurus bahianus':5209181, 'Acanthurus chirurgus':5209174,
           'Acanthurus coeruleus':5209188, 'Acanthurus tractus':None}
MAX_BYTES = 16 * 1024 * 1024
MAX_ROWS = 500
BY4 = {'http://creativecommons.org/licenses/by/4.0/',
       'https://creativecommons.org/licenses/by/4.0/'}


def fetch(url, params=None):
    uri = url + ('?' + urlencode(params) if params else '')
    request = Request(uri, headers={'User-Agent':'Mozilla/5.0', 'Accept':'application/json'})
    with urlopen(request, timeout=40) as response:
        # No raw exceptions, token URLs, or remote response contents in output.
        raw = response.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError('Metadata response exceeds fixed budget')
    return raw


def obj(raw):
    x = json.loads(raw)
    if not isinstance(x, dict):
        raise ValueError('Expected a metadata object')
    return x


def known_string(x):
    return isinstance(x, str) and bool(x.strip())


def license_class(value):
    if value is None or value == '':
        return 'missing'
    if value == 'CreativeCommons - Attribution':
        return 'attribution_unversioned'
    if value in BY4:
        return 'by4'
    # Arbitrary metadata strings are never exported.
    return 'other_or_restricted'


def summarize_docs(docrows, name, region):
    if len(docrows) > MAX_ROWS:
        raise ValueError('Document rows exceed fixed budget')
    by_process = defaultdict(list)
    markers = Counter()
    for row in docrows:
        if not isinstance(row, dict) or row.get('species') != name or (region == 'BR' and row.get('country/ocean') != 'Brazil'):
            raise ValueError('Document scope mismatch')
        pid = row.get('processid')
        if not known_string(pid):
            raise ValueError('Missing process identity')
        marker = row.get('marker_code')
        markers[marker if marker in ('COI-5P','COI-3P','12S') else 'other_or_missing'] += 1
        bin_uri = row.get('bin_uri')
        if bin_uri is not None and not (isinstance(bin_uri,str) and re.fullmatch(r'BOLD:[A-Z]{3}[0-9]{4}',bin_uri)):
            raise ValueError('Unexpected BIN value')
        # Keep only needed transient metadata; do not retain the barcode, raw
        # record, email, location, or submitter fields.
        by_process[pid].append(bin_uri)
    per_bin = Counter()
    conflicts = 0
    for values in by_process.values():
        named = set(values) - {None}
        if len(named) > 1:
            conflicts += 1
        for bin_uri in named:
            per_bin[bin_uri] += 1
    return {'documents':len(docrows),'unique_processes':len(by_process),
            'marker_documents':dict(markers),'processes_by_bin':dict(per_bin),
            'processes_without_bin':sum(not (set(v)-{None}) for v in by_process.values()),
            'processes_with_conflicting_bins':conflicts}, set(by_process)


def gbif_rows(read, key, region):
    if key is None:
        return None
    params = {'datasetKey':DATASET,'taxonKey':key,'mediaType':'StillImage','limit':100}
    if region == 'BR':
        params['country'] = 'BR'
    rows = []
    total = None
    for off in range(0, MAX_ROWS, 100):
        page = obj(read(GBIF, {**params,'offset':off}))
        if total is None:
            total = page['count']
        if type(total) is not int or not 0 <= total <= MAX_ROWS or page['count'] != total:
            raise ValueError('Unstable or excessive GBIF count')
        batch = page['results']
        if not isinstance(batch,list) or len(batch) != min(100,total-off):
            raise ValueError('Incomplete GBIF page')
        rows.extend(batch)
        if len(rows) == total:
            if not page['endOfRecords']:
                raise ValueError('GBIF pagination not complete')
            break
    if len(rows) != total or len({r['key'] for r in rows}) != len(rows):
        raise ValueError('GBIF record count mismatch')
    return rows


def summarize_media(images, docids, gbif, name, region):
    if not isinstance(images,list) or len(images)>MAX_ROWS:
        raise ValueError('Invalid bounded image list')
    image_processes=set();image_objects=set();orientations=Counter();licenses=Counter()
    rights_pairs=set();credited_pairs=set();unique_assets=set()
    for image in images:
        pid=image.get('processid');oid=image.get('object_id');asset=image.get('image_url')
        if (pid not in docids or image.get('identification') != name or
                (region=='BR' and image.get('country/ocean')!='Brazil') or
                not known_string(asset) or urlsplit(asset).hostname!='caos.boldsystems.org' or
                oid is None or oid in image_objects):
            raise ValueError('Image identity/scope mismatch')
        image_objects.add(oid);image_processes.add(pid);unique_assets.add(asset)
        orient=image.get('meta')
        orientations[orient.lower() if orient in ('Lateral','Dorsal','Ventral') else 'other_or_missing']+=1
        copyright=image.get('copyright') or {}
        license=license_class(copyright.get('license'))
        licenses[license]+=1
        if license not in ('attribution_unversioned','by4') or gbif is None:
            continue
        # Exact source media URL and process/occurrence link, not merely a
        # taxon match or a GBIF dataset-level declaration of rights.
        for record in gbif:
            if (record.get('species')!=name or record.get('occurrenceID')!=pid
                    or (region=='BR' and record.get('countryCode')!='BR')):
                continue
            for media in record.get('media',[]):
                if (media.get('identifier')!=asset or media.get('license') not in BY4
                    or media.get('title')!=f'{pid} {orient}'):
                    continue
                pair=(pid,asset)
                rights_pairs.add(pair)
                photographer=image.get('photographer');holder=copyright.get('holder')
                if (known_string(photographer) and known_string(holder) and known_string(copyright.get('institution'))
                        and media.get('creator') in (None,photographer) and media.get('rightsHolder') in (None,holder)):
                    credited_pairs.add(pair)
    return {'image_objects':len(images),'unique_assets':len(unique_assets),
            'unique_image_processes':len(image_processes),'orientations':dict(orientations),
            'source_license_classes':dict(licenses),'gbif_records':None if gbif is None else len(gbif),
            'exact_asset_process_by4_pairs':None if gbif is None else len(rights_pairs),
            'exact_pairs_with_nonconflicting_declared_credit':None if gbif is None else len(credited_pairs)}


def run_cell(read,name,key,region):
    query='tax:species:'+name+(';'+'geo:country/ocean:Brazil' if region=='BR' else '')
    summary=obj(read(BOLD+'summary',{'query':query,'fields':'specimens,species,country/ocean,inst,marker_code,bin_uri'}))
    # BOLD returns an empty object for a zero-result query. Do not turn an
    # arbitrary JSON error body or missing count into an apparent zero.
    if summary and (not isinstance(summary.get('counts'),dict) or 'specimens' not in summary['counts']):
        raise ValueError('Missing specimen summary count')
    counts=summary.get('counts') or {}
    nominal=counts.get('specimens',0)
    if type(nominal) is not int or not 0<=nominal<=MAX_ROWS:
        raise ValueError('Invalid specimen summary count')
    if nominal:
        if summary.get('species')!={name:nominal}:
            raise ValueError('Summary scope mismatch')
        result=obj(read(BOLD+'query',{'query':query,'extent':'full'}))
        token=result.get('query_id')
        if not known_string(token) or len(token)>512:
            raise ValueError('Invalid query identity')
        # Raw JSONL may include sequence and contributor metadata: read in
        # memory, project immediately, never print or save the response.
        lines=read(BOLD+'documents/'+quote(token,safe='')+'/download',{'format':'json'}).splitlines()
        docs,docids=summarize_docs([json.loads(line) for line in lines if line.strip()],name,region)
        if docs['unique_processes']!=nominal:
            raise ValueError('Summary and unique processes disagree')
        media=obj(read(BOLD+'images/'+quote(token,safe=''),None))['images']
    else:
        if summary.get('species'):
            raise ValueError('Unexpected species in empty summary')
        docs,docids=summarize_docs([],name,region);media=[]
    gbif=gbif_rows(read,key,region)
    return {'region':region,'name':name,'summary_specimens':nominal,**docs,
            **summarize_media(media,docids,gbif,name,region)}


def run(read=fetch):
    cells=[run_cell(read,name,key,region) for region in ('BR','GLOBAL') for name,key in SPECIES.items()]
    b=next(x for x in cells if x['region']=='BR' and x['name']=='Acanthurus bahianus')
    t=next(x for x in cells if x['region']=='GLOBAL' and x['name']=='Acanthurus tractus')
    return {'schema':'finder-bold-voucher-preflight-v1','checked_utc':datetime.now(timezone.utc).isoformat(),
            'cells':cells,'shared_brazil_bahianus_global_tractus_bins':sorted(set(b['processes_by_bin'])&set(t['processes_by_bin'])),
            'metadata_only':True,'image_pixels_fetched':False,'ground_truth_verified':False,
            'independence_certified':False,'model_eligible':False}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.parse_args(argv)
    try:
        result=run()
    except (OSError,ValueError,TypeError,KeyError,AttributeError):
        print('BOLD/GBIF screen incomplete: request, identity, scope, schema or bounded count failed.',file=sys.stderr)
        return 2
    print(json.dumps(result,indent=2,sort_keys=True,allow_nan=False))
    return 0


if __name__=='__main__':
    raise SystemExit(main())
