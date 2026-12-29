"""Fixed AQR original workbook acquisition; root invocation only after precommit.
Workbook structure and textual terms only. No numeric market sheet reads.
"""
from pathlib import Path
from hashlib import sha256
from urllib.request import Request,build_opener,HTTPRedirectHandler
from urllib.error import HTTPError,URLError
import io,zipfile,xml.etree.ElementTree as ET,json,os,sys
URL='https://www.aqr.com/-/media/AQR/Documents/Insights/Data-Sets/Commodities-for-the-Long-Run-Original-Paper-Data.xlsx?sc_lang=en'
TYPE='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
SIZE=272432
MOD='Wed, 20 Feb 2019 13:44:43 GMT'
N='{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
R='{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
PR='{http://schemas.openxmlformats.org/package/2006/relationships}'
class Hold(Exception):pass
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*a,**k):return None
def need(x,why):
    if not x:raise Hold(why)
def canonical(x):return json.dumps(x,sort_keys=True,indent=2,ensure_ascii=True).encode()+b'\n'
def sha(b):return sha256(b).hexdigest()
def save(path,b):
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
    need(path.read_bytes()==b,'WRITE_READBACK')
def xml(b):
    need(len(b)<=2*1024*1024 and b'<!DOCTYPE'not in b.upper() and b'<!ENTITY'not in b.upper(),'UNSAFE_XML')
    try:return ET.fromstring(b)
    except ET.ParseError:raise Hold('XML_SCHEMA')from None
def inspect(b):
    try:
      with zipfile.ZipFile(io.BytesIO(b))as z:
        files=z.infolist();names=[i.filename for i in files]
        need(1<=len(files)<=128 and len(set(names))==len(names) and sum(i.file_size for i in files)<=16*1024*1024,'ZIP_LIMIT')
        need(all(not n.startswith(('/','\\')) and '\\'not in n and '..'not in n.split('/') and ':'not in n and not n.lower().endswith('.bin') and 'externallink'not in n.lower() for n in names),'ZIP_PATH_OR_ACTIVE_CONTENT')
        need('xl/workbook.xml'in names and 'xl/_rels/workbook.xml.rels'in names and '[Content_Types].xml'in names,'WORKBOOK_LAYOUT')
        ct=z.read('[Content_Types].xml').lower();need(b'macroenabled'not in ct and b'vbaproject'not in ct,'ACTIVE_CONTENT')
        wb=xml(z.read('xl/workbook.xml'));rs=xml(z.read('xl/_rels/workbook.xml.rels'))
        rel={}
        for node in rs.findall(PR+'Relationship'):
            a=node.attrib;need(a.get('TargetMode')is None and a.get('Id')not in rel,'EXTERNAL_OR_DUP_REL')
            rel[a['Id']]=a
        sh=wb.find(N+'sheets');need(sh is not None,'SHEET_LIST')
        sheets=[]
        for e in sh.findall(N+'sheet'):
            name=e.attrib.get('name');rid=e.attrib.get(R+'id');a=rel.get(rid)
            need(type(name)is str and 1<=len(name)<=128 and a is not None and a.get('Type','').endswith('/worksheet'),'SHEET_REL')
            dest=a.get('Target','');dest=dest.lstrip('/') if dest.startswith('/xl/') else 'xl/'+dest
            need(dest in names and dest.startswith('xl/worksheets/') and dest.endswith('.xml'),'SHEET_PATH')
            sheets.append({'name':name,'xml':dest})
        need(len(sheets)>0 and len({i['name']for i in sheets})==len(sheets),'SHEET_DUP')
        rights=[x for x in sheets if x['name'].strip().casefold()in ('terms','terms of use','data terms of use','terms of use for data')]
        need(len(rights)==1,'TERMS_SHEET_AMBIGUOUS')
        t=rights[0];raw=z.read(t['xml']);tr=xml(raw)
        # Shared strings are metadata reference table; interpret referenced Terms texts only.
        ss=[]
        if 'xl/sharedStrings.xml'in names:ss=xml(z.read('xl/sharedStrings.xml')).findall(N+'si')
        cells=[];sd=tr.find(N+'sheetData');need(sd is not None,'TERMS_LAYOUT')
        for row in sd.findall(N+'row'):
            for c in row.findall(N+'c'):
                need(c.find(N+'f')is None,'TERMS_FORMULA')
                kind=c.attrib.get('t');v=c.find(N+'v')
                if kind=='s' and v is not None and v.text is not None:
                    need(v.text.isascii() and v.text.isdigit() and len(v.text)<=6 and int(v.text)<len(ss),'SHARED_INDEX')
                    s=''.join(q.text or '' for q in ss[int(v.text)].iter(N+'t'))
                elif kind=='inlineStr':s=''.join(q.text or '' for q in c.iter(N+'t'))
                elif kind=='str' and v is not None:s=v.text or ''
                elif v is None or v.text is None:continue
                else:raise Hold('TERMS_NONTEXT')
                if s.strip():cells.append({'ref':c.attrib.get('r'),'text':s})
        need(cells and sum(len(x['text'])for x in cells)<=65536,'TERMS_TEXT_EMPTY_OR_LIMIT')
        return {'sheets':sheets,'terms_sheet':t['name'],'terms_xml_sha256':sha(raw),'terms_text':cells,'market_sheets_opened':0,'numeric_return_reads':0,'terms_status':'MANUAL_REVIEW_REQUIRED'}
    except (zipfile.BadZipFile,KeyError,RuntimeError,ValueError,ET.ParseError,TypeError)as e:
      raise Hold('ZIP_XML_STRUCTURE')from None
def get():
    try:
      with build_opener(NoRedirect()).open(Request(URL,headers={'User-Agent':'Mozilla/5.0','Accept-Encoding':'identity'},method='GET'),timeout=30)as r:
        need(r.status==200 and r.geturl()==URL,'HTTP_STATUS_OR_LOCATION')
        need(r.headers.get('Content-Type','').split(';')[0].strip()==TYPE,'CONTENT_TYPE')
        need(r.headers.get('Content-Length')==str(SIZE),'CONTENT_LENGTH')
        need(r.headers.get('Last-Modified')==MOD,'LAST_MODIFIED')
        need(r.headers.get('Content-Encoding')in (None,'identity'),'CONTENT_ENCODING')
        b=r.read(SIZE+1);need(len(b)==SIZE,'BODY_LENGTH');return b
    except HTTPError:raise Hold('HTTP_STATUS_OR_REDIRECT')from None
    except (URLError,TimeoutError,OSError):raise Hold('NETWORK_OR_TIMEOUT')from None
def main():
    os.umask(0o077)
    need(len(sys.argv)==2,'EXACT_OUTPUT_REQUIRED')
    d=Path(sys.argv[1]);need(d.is_dir() and not d.is_symlink() and (d.stat().st_mode&0o777)==0o700,'PRIVATE_DIRECTORY')
    # Attempt marker is written once before any network. Never retry or overwrite.
    save(d/'source-attempt.json',canonical({'source':URL,'expected_bytes':SIZE,'expected_last_modified':MOD,'one_get_only':True}))
    raw_hash=None
    try:
        b=get();raw_hash=sha(b);save(d/'source-aqr.xlsx',b)
        z=inspect(b);save(d/'source-structure-private.json',canonical(z))
        status={'status':'CAPTURED_TERMS_REVIEW_REQUIRED','source_sha256':raw_hash,'source_bytes':len(b),'structure_sha256':sha(canonical(z)),'terms_sheet':z['terms_sheet'],'terms_xml_sha256':z['terms_xml_sha256'],'sheet_count':len(z['sheets']),'market_sheets_opened':0,'numeric_return_reads':0,'scoring_runs':0}
    except (Hold,OSError)as e:
        status={'status':'HOLD','reason':str(e)if isinstance(e,Hold)else'FILE_IO','source_sha256':raw_hash,'numeric_return_reads':0,'scoring_runs':0}
    save(d/'capture-safe.json',canonical(status));print(json.dumps(status,sort_keys=True))
    if status['status']=='HOLD':raise SystemExit(2)
if __name__=='__main__':main()
