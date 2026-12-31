"""Read-only BOLD/GBIF overlap for the two candidate Diodon species."""
import json
import sys
from datetime import datetime, timezone
from experiments import bold_voucher_preflight as bold

SPECIES={'Diodon holocanthus':5213361,'Diodon hystrix':5213374}

def run(read=bold.fetch):
    rows=[]
    for name,key in SPECIES.items():
        m=bold.obj(read('https://api.gbif.org/v1/species/match',{'name':name,'strict':'true'}))
        if (' '.join(m.get('scientificName','').split()[:2])!=name or m.get('matchType')!='EXACT'
            or m.get('status')!='ACCEPTED' or m.get('rank')!='SPECIES' or m.get('usageKey')!=key):
            raise ValueError('GBIF exact taxon mismatch')
        for region in ('BR','GLOBAL'):
            rows.append({'gbif_key':key,**bold.run_cell(read,name,key,region)})
    return {'schema':'finder-diodon-bold-pair-preflight-v1','checked_utc':datetime.now(timezone.utc).isoformat(),
            'cells':rows,'metadata_only':True,'pixels_fetched':False,'independence_certified':False,
            'model_eligible':False}

def main():
    try:out=run()
    except (ValueError,KeyError,TypeError,AttributeError,OSError,RuntimeError):
        print('Diodon specimen preflight incomplete; no partial aggregate.',file=sys.stderr);return 2
    print(json.dumps(out,sort_keys=True,indent=2));return 0

if __name__=='__main__':raise SystemExit(main())
