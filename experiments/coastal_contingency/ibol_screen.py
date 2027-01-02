import json,urllib.request,urllib.parse,urllib.error,pathlib,re
from collections import Counter
from hashlib import sha256
root=pathlib.Path(__file__).parent
base=json.loads((root/'result.json').read_text())
dataset='040c5662-da76-4782-a48e-cdea1892d14c'
def get(params):
 url='https://api.gbif.org/v1/occurrence/search?'+urllib.parse.urlencode(params)
 try:
  with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Finder scientific metadata preflight (read-only)'}),timeout=20) as r:
   raw=r.read(16_000_001)
   if len(raw)>16_000_000:raise ValueError('bound')
  return 200,json.loads(raw),sha256(raw).hexdigest()
 except urllib.error.HTTPError as e:return e.code,None,None
 except Exception as e:return type(e).__name__,None,None
out={}
for name,x in base.items():
 k=x['gbif_match']['usageKey']
 params={'datasetKey':dataset,'taxonKey':k,'mediaType':'StillImage','limit':300}
 code,obj,pin=get(params)
 item={'status':code,'response_sha256':pin,'taxon_key':k}
 out[name]=item
 if obj is not None:
  rows=obj['results'];media=[]
  for row in rows:
   for m in row.get('media',[]):
    if m.get('type')=='StillImage':
     media.append((row,m))
  def permitted(m):
   return str(m.get('license','')).strip().lower().rstrip('/') in ('https://creativecommons.org/licenses/by/4.0','http://creativecommons.org/licenses/by/4.0','https://creativecommons.org/publicdomain/zero/1.0','http://creativecommons.org/publicdomain/zero/1.0','no rights reserved','cc0')
  p=[(r,m) for r,m in media if permitted(m)]
  lat=[(r,m) for r,m in p if re.search(r'\blateral\b|side.view',str(m.get('title','')).lower())]
  exact=[(r,m) for r,m in lat if r.get('verbatimIdentification')==name]
  ident=[(r,m) for r,m in exact if r.get('catalogNumber') and r.get('identifiedBy')]
  item.update({'total_media_records':obj['count'],'enumerated_records':len(rows),'complete':len(rows)==obj['count'],
  'all_media_entries':len(media),'permissive_entries':len(p),'lateral_title_entries':len(lat),
  'exact_verbatim_lateral_entries':len(exact),'exact_verbatim_lateral_distinct_occurrences':len({r['key'] for r,m in exact}),
  'exact_lateral_catalog_identifier_entries':len(ident),'lateral_distinct_asset_urls':len({m['identifier'] for r,m in lat if m.get('identifier')}),
  'br_permissive_entries':sum(r.get('countryCode')=='BR' for r,m in p),
  'br_exact_verbatim_lateral_entries':sum(r.get('countryCode')=='BR' for r,m in exact),
  'permissive_media_license_counts':dict(Counter(m.get('license') for r,m in p)),
  'not_independent_or_visually_verified':True})
 (root/'ibol.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n')
 print(name,item,flush=True)
 if code in (403,429,503):break
