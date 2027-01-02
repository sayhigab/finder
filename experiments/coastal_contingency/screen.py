import json,urllib.request,urllib.parse,urllib.error,pathlib,time,re
from collections import Counter
from hashlib import sha256
root=pathlib.Path(__file__).parent
plan=json.loads((root/'plan.json').read_text())
def get(url):
 try:
  req=urllib.request.Request(url,headers={"User-Agent":"Finder scientific metadata preflight (read-only)"})
  with urllib.request.urlopen(req,timeout=25) as r:
   raw=r.read(16_000_001)
   if len(raw)>16_000_000: raise ValueError("response bound")
   return r.status,raw
 except urllib.error.HTTPError as e: return e.code,b''
 except Exception as e:return type(e).__name__,b''
def call(url,params):
 code,raw=get(url+'?'+urllib.parse.urlencode(params))
 return code,json.loads(raw) if code==200 else None,sha256(raw).hexdigest() if raw else None
def lic(v):
 v=str(v or '').lower().strip().rstrip('/')
 return bool(re.fullmatch(r'https?://creativecommons\.org/(?:licenses/by/(?:[1234]\.0)|publicdomain/(?:zero|mark)/1\.0)',v) or v in ('cc0','cc0 1.0','cc by 4.0','public domain'))
def identify_media(media):
 return ' '.join(str(media.get(k) or '') for k in ('title','description')).lower()
def summarize(rows,name):
 eligible=[]
 for x in rows:
  for m in x.get('media',[]):
   if m.get('type')!='StillImage' or not lic(m.get('license')):continue
   eligible.append((x,m,identify_media(m)))
 uniq={m.get('identifier') for x,m,t in eligible if m.get('identifier')}
 book=lambda t: bool(re.search(r'register|ledger|catalog(?:ue)? page|catalog card|label|field notes',t))
 radio=lambda t: bool(re.search(r'radiograph|x-ray|xray|computed tomography|(?:^|\W)rad(?:$|\W)',t))
 lateral=lambda t: bool(re.search(r'lateral|side view|side-view',t)) and not (book(t) or radio(t))
 records={x.get('key') for x,m,t in eligible}
 known_exact=[(x,m,t) for x,m,t in eligible if x.get('species')==name and str(x.get('verbatimScientificName') or x.get('scientificName') or '').startswith(name)]
 return {'rows':len(rows),'permissive_entries':len(eligible),'permissive_records':len(records),'permissive_distinct_asset_urls':len(uniq),
 'register_or_label_entries':sum(book(t) for _,_,t in eligible),'radiograph_entries':sum(radio(t) for _,_,t in eligible),
 'explicit_lateral_entries':sum(lateral(t) for _,_,t in eligible),'explicit_lateral_distinct_urls':len({m.get('identifier') for _,m,t in eligible if lateral(t) and m.get('identifier')}),
 'unresolved_modality_entries':sum(not(book(t) or radio(t) or lateral(t)) for _,_,t in eligible),
 'declared_exact_name_entries':len(known_exact),
 'institutions':dict(Counter((x.get('institutionCode') or 'unknown') for x,m,t in eligible)),
 'brazilian_permissive_records':len({x.get('key') for x,m,t in eligible if x.get('countryCode')=='BR'}),
 'brazilian_distinct_urls':len({m.get('identifier') for x,m,t in eligible if x.get('countryCode')=='BR' and m.get('identifier')}),
 'brazilian_explicit_lateral_entries':sum(lateral(t) and x.get('countryCode')=='BR' for x,m,t in eligible),
 'records_not_independent_groups':True}
results={}
stop_gbif=stop_worms=False
for group,names in plan['genera'].items():
 for name in names:
  print(name,flush=True)
  row={}
  if not stop_worms:
   code,raw=get('https://www.marinespecies.org/rest/AphiaRecordsByName/'+urllib.parse.quote(name)+'?like=false&marine_only=true')
   row['worms_status']=code
   if code in (403,429,503):stop_worms=True
   if code==200:
    rec=json.loads(raw);row['worms']=[{k:x.get(k) for k in ('AphiaID','scientificname','status','valid_name','family','rank')} for x in rec if x.get('scientificname')==name]
  if not stop_gbif:
   code,match,pin=call('https://api.gbif.org/v1/species/match',{'name':name,'strict':'true'})
   row['gbif_match_status']=code
   if code in (403,429,503):stop_gbif=True
   if match is not None:
    row['gbif_match']={k:match.get(k) for k in ('usageKey','scientificName','canonicalName','matchType','status','rank')}
    if match.get('canonicalName')==name and match.get('matchType')=='EXACT' and match.get('status')=='ACCEPTED':
     p={'taxonKey':match['usageKey'],'basisOfRecord':'PRESERVED_SPECIMEN','mediaType':'StillImage','limit':300}
     code,o,pin=call('https://api.gbif.org/v1/occurrence/search',p)
     row['gbif_status']=code
     if code in (403,429,503):stop_gbif=True
     if o is not None:
      records=o['results'];total=o['count'];row.update({'global_count':total,'initial_response_sha256':pin})
      off=len(records)
      while off<total and off<1500 and not stop_gbif:
       code,new,pin=call('https://api.gbif.org/v1/occurrence/search',dict(p,offset=off))
       if code in (403,429,503):stop_gbif=True
       if not new or not new['results']:break
       records+=new['results'];off=len(records)
      row['complete_global']=len(records)==total
      row['global_summary']=summarize(records,name)
      # Do not write individual records/personal IDs or raw image data.
      if not stop_gbif:
       code,br,pin=call('https://api.gbif.org/v1/occurrence/search',dict(p,country='BR'))
       row['br_status']=code
       if code in (403,429,503):stop_gbif=True
       if br is not None:
        row['br_count']=br['count'];row['br_complete']=len(br['results'])==br['count'];row['br_summary']=summarize(br['results'],name)
  results[name]=row
  (root/'result.json').write_text(json.dumps(results,sort_keys=True,indent=2)+'\n')
  print({k:v for k,v in row.items() if k in ('global_count','br_count','global_summary','worms_status','gbif_status')},flush=True)
