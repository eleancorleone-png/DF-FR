from pathlib import Path
import hashlib,zipfile,xml.etree.ElementTree as ET,json
from datetime import datetime,timedelta
p=Path.home()/'df-fr-fusion-f06-usmpd-20261228-private'/'USMPD.xlsx'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='5feac163a18b67d403b65007df31ee17d4e99c5d05d823f828908bb74b265bae'
ns={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
with zipfile.ZipFile(p) as z:
    ss=[''.join(x.itertext()) for x in ET.fromstring(z.read('xl/sharedStrings.xml'))] if 'xl/sharedStrings.xml' in z.namelist() else []
    def rows(i):return ET.fromstring(z.read(f'xl/worksheets/sheet{i}.xml')).findall('m:sheetData/m:row',ns)
    def val(c):
        v=c.find('m:v',ns)
        if c.get('t')=='s':return ss[int(v.text)]
        if c.get('t')=='inlineStr':return ''.join(c.find('m:is',ns).itertext())
        return v.text if v is not None else None
    for r in rows(1):
        print(' | '.join(str(val(c)) for c in r.findall('m:c',ns) if c.get('t') in ('s','inlineStr')))
    for i in (2,4):
        dates=[]
        for r in rows(i)[1:]:
            c=next((c for c in r.findall('m:c',ns) if c.get('r')=='A'+r.get('r')),None)
            if c is None:continue
            v=val(c)
            if c.get('t') in ('s','inlineStr','d'): dates.append(v)
            else:dates.append((datetime(1899,12,30)+timedelta(days=float(v))).date().isoformat())
        print('DATE_METADATA',i,len(dates),min(dates),max(dates),'unique',len(set(dates)))
