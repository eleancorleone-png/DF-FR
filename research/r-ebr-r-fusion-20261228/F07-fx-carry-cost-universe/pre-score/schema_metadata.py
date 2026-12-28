from pathlib import Path
import zipfile,xml.etree.ElementTree as E,datetime as dt
p=Path.home()/'df-fr-fusion-f07-fx-carry-20261228-private';n={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
for name in ('gross','net'):
 with zipfile.ZipFile(p/(name+'.xlsx')) as z:
  st=E.fromstring(z.read('xl/styles.xml'))
  formats={x.get('numFmtId'):x.get('formatCode') for x in st.findall('m:numFmts/m:numFmt',n)}
  xfs=[x.get('numFmtId') for x in st.findall('m:cellXfs/m:xf',n)]
  for i in (1,2,3,4,5,6):
   rr=E.fromstring(z.read(f'xl/worksheets/sheet{i}.xml')).findall('m:sheetData/m:row',n)
   dates=[]
   for row in rr[1:]:
    c=next(x for x in row.findall('m:c',n) if x.get('r')=='A'+row.get('r'))
    v=c.find('m:v',n).text
    dates.append(dt.datetime.strptime(v,'%Y%m%d').date().isoformat())
   styles=[(x.get('r'),x.get('s','0'),xfs[int(x.get('s','0'))],formats.get(xfs[int(x.get('s','0'))])) for x in rr[2].findall('m:c',n)]
   print(name,i,len(dates),dates[0],dates[-1],len(set(dates)),styles)
