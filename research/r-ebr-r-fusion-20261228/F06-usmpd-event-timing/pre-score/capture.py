from pathlib import Path
from urllib.request import Request,build_opener,HTTPRedirectHandler
from datetime import datetime,timezone
import hashlib,json,zipfile,xml.etree.ElementTree as ET
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*a,**kw): return None
p=Path.home()/'df-fr-fusion-f06-usmpd-20261228-private'
p.mkdir(mode=0o700,exist_ok=True)
url='https://www.frbsf.org/wp-content/uploads/USMPD.xlsx?2026-12-24'
dst=p/'USMPD.xlsx'
assert not dst.exists(), 'already acquired; refuse duplicate'
begin=datetime.now(timezone.utc).isoformat()
with build_opener(NoRedirect()).open(Request(url,headers={'User-Agent':'DF-FR personal noncommercial research'}),timeout=40) as r:
    assert r.status==200 and r.geturl()==url
    b=r.read(2_000_001); assert len(b)<=2_000_000
    h={k:r.headers.get(k) for k in ('Content-Type','Last-Modified','ETag','Date')}
with dst.open('xb') as f: f.write(b)
ns={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
with zipfile.ZipFile(dst) as z:
    wb=ET.fromstring(z.read('xl/workbook.xml'))
    names=[x.attrib['name'] for x in wb.findall('m:sheets/m:sheet',ns)]
    strings=[]
    if 'xl/sharedStrings.xml' in z.namelist():
        strings=[''.join(x.itertext()) for x in ET.fromstring(z.read('xl/sharedStrings.xml'))]
    meta=[]
    for i,name in enumerate(names,1):
        filename=f'xl/worksheets/sheet{i}.xml'
        if filename not in z.namelist(): continue
        root=ET.fromstring(z.read(filename))
        d=root.find('m:dimension',ns)
        rows=root.findall('m:sheetData/m:row',ns)
        headers=[]
        # Only schema first physical row; reject non-string cells rather than expose values
        for c in rows[0].findall('m:c',ns) if rows else []:
            v=c.find('m:v',ns)
            typ=c.get('t')
            if typ=='s' and v is not None: headers.append([c.get('r'),strings[int(v.text)]])
            elif typ=='inlineStr': headers.append([c.get('r'),''.join(c.find('m:is',ns).itertext())])
            else: headers.append([c.get('r'),'NON_STRING'])
        meta.append({'sheet':name,'dimension':d.get('ref') if d is not None else None,'row_count':len(rows),'headers':headers})
receipt={'url':url,'get_count':1,'http':200,'start_utc':begin,'end_utc':datetime.now(timezone.utc).isoformat(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'headers':h,'sheets':meta,'financial_values_emitted':False}
(p/'capture.json').write_text(json.dumps(receipt,ensure_ascii=True,indent=2)+'\n')
print(json.dumps(receipt,ensure_ascii=True))
