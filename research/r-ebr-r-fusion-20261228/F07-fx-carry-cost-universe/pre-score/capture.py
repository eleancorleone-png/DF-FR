from pathlib import Path
from urllib.request import Request,build_opener,HTTPRedirectHandler
from urllib.parse import urlparse
from datetime import datetime,timezone
import hashlib,json,zipfile,xml.etree.ElementTree as ET
class OfficialExport(HTTPRedirectHandler):
 def redirect_request(self,req,fp,code,msg,headers,newurl):
  p=urlparse(newurl)
  if p.scheme!='https' or not(p.hostname=='docs.google.com' or p.hostname.endswith('.googleusercontent.com')):
   raise RuntimeError('nonpublic export redirect')
  return super().redirect_request(req,fp,code,msg,headers,newurl)
p=Path.home()/'df-fr-fusion-f07-fx-carry-20261228-private'
p.mkdir(mode=0o700,exist_ok=True)
urls={'gross':'https://docs.google.com/spreadsheets/d/1mLb2pmU1QKFo2K2YU6xsUX41OGLTe33b/export?format=xlsx','net':'https://docs.google.com/spreadsheets/d/1BLHEQgcAaWISdkJtkpfkZmEWfuB9Eb5h/export?format=xlsx'}
ns={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
def meta(b):
 with zipfile.ZipFile(__import__('io').BytesIO(b)) as z:
  wb=ET.fromstring(z.read('xl/workbook.xml'))
  names=[x.attrib['name'] for x in wb.findall('m:sheets/m:sheet',ns)]
  strings=[''.join(x.itertext()) for x in ET.fromstring(z.read('xl/sharedStrings.xml'))] if 'xl/sharedStrings.xml' in z.namelist() else []
  out=[]
  for i,name in enumerate(names,1):
   target=f'xl/worksheets/sheet{i}.xml'
   if target not in z.namelist():continue
   root=ET.fromstring(z.read(target));rows=root.findall('m:sheetData/m:row',ns);dim=root.find('m:dimension',ns);h=[]
   for r in rows[:3]:
    x=[]
    for c in r.findall('m:c',ns):
     v=c.find('m:v',ns);typ=c.get('t')
     if typ=='s' and v is not None:x.append([c.get('r'),strings[int(v.text)]])
     elif typ=='inlineStr':x.append([c.get('r'),''.join(c.find('m:is',ns).itertext())])
     else:x.append([c.get('r'),'NON_STRING'])
    h.append(x)
   out.append({'sheet':name,'dimension':dim.get('ref') if dim is not None else None,'rows':len(rows),'first_three_schema_only':h})
  return out
for kind,url in urls.items():
 dst=p/(kind+'.xlsx');assert not dst.exists(),'already acquired; no repeat'
 start=datetime.now(timezone.utc).isoformat()
 try:
  with build_opener(OfficialExport()).open(Request(url,headers={'User-Agent':'DF-FR noncommercial academic research'}),timeout=45) as r:
   assert r.status==200
   b=r.read(8_000_001);assert len(b)<8_000_001
   h={k:r.headers.get(k) for k in ('Content-Type','Last-Modified','ETag')}
   assert b[:4]==b'PK\x03\x04','not xlsx'
   endhost=urlparse(r.geturl()).hostname
  with dst.open('xb') as f:f.write(b)
  o={'kind':kind,'public_author_url':url,'http_status':200,'one_export_request':True,'final_host':endhost,'start_utc':start,'end_utc':datetime.now(timezone.utc).isoformat(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'headers':h,'sheets':meta(b),'financial_values_emitted':False}
  with (p/(kind+'-capture.json')).open('x') as f:json.dump(o,f,indent=2);f.write('\n')
  print(json.dumps(o))
 except Exception as e:
  print(json.dumps({'kind':kind,'status':'HOLD','exception_type':type(e).__name__,'http_status':getattr(e,'code',None),'no_retry':True}));break
