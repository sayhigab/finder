"""Check nominal BOLD BIN overlap with all alternate Diodon names.

A summary is not a voucher adjudication or barcode species proof.
"""
import json
import sys
from datetime import datetime, timezone
from experiments import bold_voucher_preflight as bold

NAMES=('Diodon holocanthus','Diodon hystrix','Diodon eydouxii','Diodon liturosus',
       'Diodon nicthemerus','Diodon bocagei','Atopomycterus bocagei')

def read_name(name,read):
    obj=bold.obj(read(bold.BOLD+'summary',{'query':'tax:species:'+name,'fields':'specimens,species,bin_uri'}))
    if not obj:return {'specimens':0,'bins':{}}
    n=(obj.get('counts') or {}).get('specimens');bins=obj.get('bin_uri') or {}
    if (type(n) is not int or n<1 or obj.get('species')!={name:n} or not isinstance(bins,dict)
        or any(not isinstance(k,str) or not k.startswith('BOLD:') or type(v) is not int or v<1 or v>n for k,v in bins.items())):
        raise ValueError('Unresolved BOLD summary scope')
    return {'specimens':n,'bins':bins}

def run(read=bold.fetch):
    rows={name:read_name(name,read) for name in NAMES}
    shared={}
    for t in NAMES[:2]:
        shared[t]={n:sorted(set(rows[t]['bins'])&set(rows[n]['bins'])) for n in NAMES[2:]
                   if set(rows[t]['bins'])&set(rows[n]['bins'])}
    return {'schema':'finder-diodon-congener-bin-preflight-v1','checked_utc':datetime.now(timezone.utc).isoformat(),
            'nominal_summary':rows,'targets_overlap_with_other_names':shared,
            'measurement':'nominal specimen summary, not specimen identity confirmation',
            'pixels_fetched':False,'automatic_positive_labels_allowed':False,'model_eligible':False}

def main():
    try:out=run()
    except (ValueError,KeyError,TypeError,OSError,RuntimeError,AttributeError):
        print('Diodon congener summary incomplete; no partial aggregate.',file=sys.stderr);return 2
    print(json.dumps(out,sort_keys=True,indent=2));return 0

if __name__=='__main__':raise SystemExit(main())
