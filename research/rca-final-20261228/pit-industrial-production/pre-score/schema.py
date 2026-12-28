import zipfile,xml.etree.ElementTree as E,pathlib,json,hashlib
p=pathlib.Path('/home/northstarlab/df-fr-pit-ipt-20261228-private')
n={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
with zipfile.ZipFile(p/'source.xlsx') as z:
 strings=[''.join(v.text or '' for v in t.iter('{'+n['m']+'}t')) for t in E.fromstring(z.read('xl/sharedStrings.xml')).findall('m:si',n)]
 def val(c):
  v=c.findtext('m:v',default='',namespaces=n)
  return strings[int(v)] if c.attrib.get('t')=='s' and v else v
 t=E.fromstring(z.read('xl/worksheets/sheet1.xml'))
 rows=[(r.attrib.get('r'),[c for c in r.findall('m:c',n) if c.find('m:v',n) is not None]) for r in t.findall('m:sheetData/m:row',n)]
 rows=[(r,c) for r,c in rows if c]
 head=rows[0][1]
 r={'dimension':t.find('m:dimension',n).attrib,'nonempty_rows':len(rows),'header_count':len(head),'header_first':[(x.attrib['r'],val(x)) for x in head[:8]],'header_last':[(x.attrib['r'],val(x)) for x in head[-5:]],'date_labels':[(rr,val(c[0])) for rr,c in rows[1:4]+rows[-3:]],'initial_read_error':'IndexError on formatting-only blank row; R1 filters non-value cells; no scoring'}
 (p/'schema-receipt.json').write_text(json.dumps(r,indent=2)+'\n')
 print(json.dumps(r))
