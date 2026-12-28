import pathlib,json,zipfile,xml.etree.ElementTree as E,hashlib,re
p=pathlib.Path('/home/northstarlab/df-fr-fusion-spf-20261228-private');n={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
with zipfile.ZipFile(p/'spf.xlsx') as z:
 w=E.fromstring(z.read('xl/workbook.xml'));t=E.fromstring(z.read('xl/worksheets/sheet1.xml'))
 st=[''.join(v.text or '' for v in x.iter('{'+n['m']+'}t')) for x in E.fromstring(z.read('xl/sharedStrings.xml')).findall('m:si',n)]
 def val(c):
  v=c.findtext('m:v',default='',namespaces=n);return st[int(v)] if c.attrib.get('t')=='s' and v else v
 rows=[(r.attrib['r'],[c for c in r.findall('m:c',n) if c.find('m:v',n) is not None]) for r in t.findall('m:sheetData/m:row',n)]
 rows=[(i,c) for i,c in rows if c]
 r={'sheets':[(x.attrib.get('name'),x.attrib.get('sheetId')) for x in w.findall('m:sheets/m:sheet',n)],'dimension':t.find('m:dimension',n).attrib,'nonempty_rows':len(rows),'header':[(x.attrib['r'],val(x)) for x in rows[0][1]],'first_last_date_labels':[(i,[(c.attrib['r'],val(c)) for c in cs[:2]]) for i,cs in rows[1:3]+rows[-2:]]}
f=pathlib.Path('/home/northstarlab/df-fr-ebr-r-mm-actual-20261228-private/F-F_Research_Data_Factors_CSV.zip')
r['prior_market_sha256']=hashlib.sha256(f.read_bytes()).hexdigest();r['release_bytes']=(p/'release-dates.txt').stat().st_size
(p/'schema-receipt.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
