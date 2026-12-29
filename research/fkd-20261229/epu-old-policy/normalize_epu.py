"""Exact narrow OOXML normalizer for reviewed EPU old headline. No network or return access."""
from pathlib import Path
from hashlib import sha256
from decimal import Decimal,InvalidOperation
import argparse,io,json,os,re,zipfile,xml.etree.ElementTree as ET
from compile_targets import canonical,INPUT,SCHEMA,SERIES
RAW='65726ae20e1ef3b8efaffb3160c0240830c5a61cd2ebe004516efe77f3301ad8'
XLSX='d1d2e277438967e4e854469f7810c73de6e95c6910d9457960459711dd48b399'
SHEET='813488b4b1c8775e7975c4e56fa040ed8b8c12f021d22f9e6e3ac6fbc0abdeb3'
SHARED='d53fa102fc39e7426200b095e3ebdc81076c6f6a89a3a4aa4570f52f0d366f'
REVIEW='c90ee63c64951d2c51aea56d4b8c2bc81e66856c0b567316da2a18711c7f6bfa'
SOURCE_SIZE=138933
MEMBER='US_Policy_Uncertainty_Data.xlsx'
EXPECTED_INNER={'[Content_Types].xml':934,'_rels/.rels':278,'xl/_rels/workbook.xml.rels':688,'xl/sharedStrings.xml':1115,'xl/styles.xml':676,'xl/workbook.xml':372,'xl/worksheets/sheet1.xml':41543,'xl/worksheets/sheet2.xml':86127}
N='{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
REL='{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
PKG='{http://schemas.openxmlformats.org/package/2006/relationships}'
def need(ok,why):
    if not ok:raise ValueError(why)
def hashb(b):return sha256(b).hexdigest()
def xml(b):
    need(len(b)<=131072 and b'<!DOCTYPE' not in b.upper() and b'<!ENTITY' not in b.upper(),'UNSAFE_XML')
    return ET.fromstring(b)
def value_element(c):
    v=c.findall(N+'v');need(len(v)==1 and v[0].text is not None,'CELL_VALUE')
    return v[0].text
def txt(c,si,kind):
    need(c is not None and not c.findall(N+'f'),'CELL_FORMULA_OR_MISSING')
    if kind=='shared':
        need(c.attrib.get('t')=='s','SHARED_TYPE')
        i=value_element(c);need(re.fullmatch(r'[0-9]{1,4}',i) is not None and int(i)<len(si),'SHARED_INDEX')
        s=si[int(i)];t=s.findall(N+'t');need(len(t)==1 and t[0].text is not None,'SHARED_SHAPE')
        return t[0].text
    need(c.attrib.get('t') in (None,'n'),'NUMERIC_TYPE')
    return value_element(c)
def canonical_index(raw):
    need(type(raw) is str and re.fullmatch(r'[+]?[0-9]{1,12}(?:\.[0-9]{1,20})?(?:[eE][+-]?[0-9]{1,2})?',raw)is not None,'INDEX_NUM_SYNTAX')
    try:d=Decimal(raw)
    except InvalidOperation:raise ValueError('INDEX_NUM_SYNTAX') from None
    need(d.is_finite() and d>=0,'INDEX_DOMAIN')
    # Decimal format preserves the exact numeric value; no arithmetic/context rounding.
    s=format(d,'f')
    if '.' in s:s=s.rstrip('0').rstrip('.')
    need(re.fullmatch(r'(?:0|[1-9][0-9]{0,11})(?:\.[0-9]{1,16})?',s)is not None,'INDEX_PRECISION_HOLD')
    return s
def rows_from(sheet_xml,shared_xml):
    si=xml(shared_xml).findall(N+'si')
    sr=xml(sheet_xml);data=sr.findall(N+'sheetData')
    need(len(data)==1,'SHEET_DATA')
    rr=data[0].findall(N+'row');need(len(rr)==335,'ROW_COUNT')
    out=[];dates=[]
    for i,row in enumerate(rr,1):
        need(row.attrib.get('r')==str(i),'ROW_SEQUENCE')
        cells=row.findall(N+'c');cs={c.attrib.get('r'):c for c in cells};expected=[f'{a}{i}' for a in 'ABC']
        need(len(cells)==3 and set(cs)==set(expected),'COLUMN_SHAPE')
        A,B,C=[cs[v]for v in expected]
        if i==1:
            need([txt(c,si,'shared')for c in (A,B,C)]==['Year','Month','Baseline_overall_index'],'HEADER')
            continue
        if i==335:
            need(txt(A,si,'shared')=='Source: Scott Baker, Nicholas Bloom and Steven J. Davis at www.PolicyUncertainty.com.  These data can be used freely with attribution to the authors and the website.','FOOTER')
            need(not B.findall(N+'v') and not C.findall(N+'v') and not B.findall(N+'f') and not C.findall(N+'f'),'FOOTER_SHAPE')
            continue
        y,m=txt(A,si,'shared'),txt(B,si,'numeric')
        need(re.fullmatch('[0-9]{4}',y)is not None and re.fullmatch('[0-9]{1,2}',m)is not None and 1<=int(m)<=12,'DATE_LABEL')
        d=int(y)*100+int(m);dates.append(d)
        need(C.attrib.get('t') in (None,'n') and len(C.findall(N+'v'))==1 and not C.findall(N+'f'),'HEADLINE_STRUCTURE')
        # Do not access C/v text outside the exact required input month set.
        if d in INPUT:out.append([d,canonical_index(txt(C,si,'numeric'))])
    expected=[];y,m=1985,1
    while y*100+m<=201209:
        expected.append(y*100+m);m+=1
        if m==13:y,m=y+1,1
    need(dates==expected and [r[0]for r in out]==INPUT,'EXACT_DATE_COVERAGE')
    return out
def private_read(p,size,h):
    need(p.is_file() and not p.is_symlink() and (p.stat().st_mode&0o777)==0o600 and p.stat().st_size==size,'PRIVATE_PIN')
    b=p.read_bytes();need(len(b)==size and hashb(b)==h,'FILE_HASH')
    return b
def normalize(source,review):
    b=private_read(source,SOURCE_SIZE,RAW);private_read(review,2000,REVIEW)
    with zipfile.ZipFile(io.BytesIO(b))as outer:
        oz=outer.infolist();need([(i.filename,i.file_size)for i in oz]==[(MEMBER,25009),('All_Daily_Policy_Data.csv',272703)] or {i.filename:i.file_size for i in oz}=={MEMBER:25009,'All_Daily_Policy_Data.csv':272703} and len(oz)==2,'OUTER_LAYOUT')
        # Do not read the daily CSV member.
        wb=outer.read(MEMBER)
    need(len(wb)==25009 and hashb(wb)==XLSX,'XLSX_PIN')
    with zipfile.ZipFile(io.BytesIO(wb))as z:
        iz=z.infolist();need(len(iz)==len(EXPECTED_INNER) and {i.filename:i.file_size for i in iz}==EXPECTED_INNER and sum(i.file_size for i in iz)<=16*1024*1024,'INNER_LAYOUT')
        root=xml(z.read('xl/workbook.xml'))
        sh=root.find(N+'sheets');need(sh is not None and [(x.attrib.get('name'),x.attrib.get(REL+'id'))for x in sh.findall(N+'sheet')]==[('Main Index','rId1'),('Components','rId4')],'WORKBOOK_SHEET')
        rels=xml(z.read('xl/_rels/workbook.xml.rels'));target=[x.attrib for x in rels.findall(PKG+'Relationship') if x.attrib.get('Id')=='rId1']
        need(len(target)==1 and target[0].get('Target')=='worksheets/sheet1.xml' and target[0].get('Type')=='http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet' and 'TargetMode'not in target[0],'WORKBOOK_RELATIONSHIP')
        sheet=z.read('xl/worksheets/sheet1.xml');shared=z.read('xl/sharedStrings.xml')
        need(hashb(sheet)==SHEET and hashb(shared)==SHARED,'XML_HASH')
        # Do not open Components member. All selected input cells logically converted only here.
        out=rows_from(sheet,shared)
    return {'schema':SCHEMA,'raw_sha256':RAW,'review_sha256':REVIEW,'series':SERIES,'rows':out}
def main():
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--review',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();os.umask(0o077)
    try:
        b=canonical(normalize(a.source,a.review));fd=os.open(a.output,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,'wb')as f:f.write(b);f.flush();os.fsync(f.fileno())
        need(a.output.read_bytes()==b,'OUTPUT_READBACK')
        print(json.dumps({'status':'NORMALIZED_INDEX_INPUT_ONLY','sha256':hashb(b),'rows':len(INPUT),'numeric_return_reads':0,'scoring_runs':0},sort_keys=True))
    except (ValueError,TypeError,KeyError,OSError,ET.ParseError,zipfile.BadZipFile,RuntimeError):raise SystemExit('HOLD_SOURCE_OR_SCHEMA') from None
if __name__=='__main__':main()
