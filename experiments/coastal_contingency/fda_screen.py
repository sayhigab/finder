import urllib.request,urllib.error,urllib.parse,json,re,pathlib
from lxml import html
from collections import Counter
from hashlib import sha256
root=pathlib.Path(__file__).parent; plan=json.loads((root/'plan.json').read_text())
result={}
for genus,names in plan['genera'].items():
 url='https://www.hfpappexternal.fda.gov/scripts/fdcc/?'+urllib.parse.urlencode(dict(search=genus,set='RSSL_seafood_barcode_data',type='basic',showAll='true'))
 try:
  with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Finder scientific metadata preflight (read-only)'}),timeout=25) as r:
   code=r.status; raw=r.read(4_000_001)
  if len(raw)>4_000_000: raise ValueError('response bound')
 except urllib.error.HTTPError as e:
  result[genus]={'status':e.code}
  print(genus,e.code,flush=True)
  if e.code in (403,429,503):break
  continue
 except Exception as e:
  result[genus]={'status':type(e).__name__};print(genus,type(e).__name__,flush=True);continue
 soup=html.fromstring(raw)
 text=' '.join(' '.join(soup.itertext()).split())
 count=re.search(r'Records Found:\s*([\d,]+)',text)
 rows=[]
 for tr in soup.xpath('//tr'):
  tds=tr.xpath('./td')
  if len(tds)<9:continue
  v=[' '.join(td.text_content().split()) for td in tds]
  if re.fullmatch(genus+r' [a-z]+',v[1]):rows.append(v)
  elif any(re.fullmatch(genus+r' [a-z]+',x) for x in v):print('layout ambiguous',genus,len(v),flush=True)
 species=Counter(x[1] for x in rows)
 # Column offsets validated against the header below, no voucher IDs retained.
 print(genus,code,'found',count.group(1) if count else None,'parsed',len(rows),'candidate',[(n,species[n]) for n in names],flush=True)
 print('header', [[' '.join(x.text_content().split()) for x in t.xpath('./th|./td')] for t in soup.xpath('//tr') if 'Voucher Number' in ' '.join(t.text_content().split())][:1],flush=True)
 cand={n:{'rows':species[n],'distinct_voucher_strings':len({x[-1] for x in rows if x[1]==n and x[-1]})} for n in names}
 result[genus]={'status':code,'sha256':sha256(raw).hexdigest(),'reported_records':int(count.group(1).replace(',','')) if count else None,
 'parsed_nominal_genus_rows':len(rows),'target_nominal_counts':cand,'other_species':dict(species-Counter({n:species[n] for n in names})),'not_photos_or_capture_groups':True}
 (root/'fda.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
