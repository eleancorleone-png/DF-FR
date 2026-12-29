#!/usr/bin/env python3
'''Single fixed source acquisition, prefix metadata only. No return values parsed.'''
import csv, hashlib, io, json, os, re, stat, sys, urllib.request, urllib.error
from datetime import datetime, timezone
from pathlib import Path
from zipfile import ZipFile, BadZipFile

URL = 'https://mba.tuck.dartmouth.edu/pages/faculty/Ken.french/ftp_202412/Portfolios_Formed_on_NI_CSV.zip'
SIZE = 124064
CTYPE = 'application/x-zip-compressed'
LM = 'Thu, 22 May 2025 19:03:04 GMT'
ETAG = '"22af3b254ccbdb1:0"'
TITLES = ('Average Value Weighted Returns -- Monthly', 'Value Weighted Returns -- Monthly')
LIMIT = 10*1024*1024
class Gate(Exception): pass
def need(condition, reason):
    if not condition: raise Gate(reason)
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a,**kw): return None
def now(): return datetime.now(timezone.utc).isoformat()
def digest(b): return hashlib.sha256(b).hexdigest()
def write_once(path, b):
    with path.open('xb') as f:
        f.write(b); f.flush(); os.fsync(f.fileno())
    need(digest(path.read_bytes()) == digest(b), 'PRIVATE_READBACK')
def json_once(path, obj):
    write_once(path, (json.dumps(obj, sort_keys=True, indent=2)+'\n').encode())
def parse_prefix(raw):
    try:
        with ZipFile(io.BytesIO(raw)) as z:
            members=z.infolist()
            need(len(members)==1,'ZIP_MEMBER_COUNT')
            m=members[0]
            name=m.filename
            mode=(m.external_attr>>16)&0xffff
            need(re.fullmatch(r'[A-Za-z0-9_.-]+[.]csv',name,re.I) is not None and not name.startswith('.') and not m.is_dir() and not (m.flag_bits&1) and not stat.S_ISLNK(mode), 'ZIP_MEMBER_PATH_OR_ACTIVE')
            need(0<m.file_size<=LIMIT,'ZIP_MEMBER_LIMIT')
            prefix=[]
            found=None
            with z.open(m) as f:
                for _ in range(80):
                    part=f.readline(4097)
                    need(part and len(part)<=4096,'PREFIX_LENGTH_OR_EOF')
                    line=part.decode('ascii','strict').rstrip('\r\n')
                    # Detect date-shaped data first cell, never save/parse its values.
                    first=line.split(',',1)[0].strip().strip('"')
                    need(not re.fullmatch(r'\d{4}|\d{6}|\d{8}',first),'DATA_ROW_BEFORE_SCHEMA')
                    if found and line.strip():
                        header=next(csv.reader([line],strict=True))
                        need(2<=len(header)<=64 and header[0].strip()=='' and all(s.strip() for s in header[1:]) and len(set(s.strip() for s in header[1:]))==len(header)-1,'HEADER_SHAPE')
                        return {'member':name,'member_declared_bytes':m.file_size,
                                'member_crc32':format(m.CRC,'08x'),
                                'preamble_lines':prefix,'section_title':found,
                                'raw_header_line':line,'column_count':len(header)-1,
                                'return_value_conversions':0,
                                'exact_semantics':'PENDING_AUTHOR_REVIEW'}
                    if line.strip() in TITLES:
                        found=line.strip()
                    elif not found:
                        prefix.append(line)
            raise Gate('SECTION_TITLE_OR_HEADER_MISSING')
    except (UnicodeError,csv.Error): raise Gate('SCHEMA_ENCODING_OR_CSV') from None
    except (BadZipFile,RuntimeError,NotImplementedError,ValueError,OSError): raise Gate('ZIP_OR_PREFIX_READ') from None
def main():
    os.umask(0o077)
    need(len(sys.argv)==2,'ARGUMENT_SCOPE')
    arg=Path(sys.argv[1])
    root=arg.resolve()
    need(root==Path('/home/northstarlab/df-fr-fkd-ni-20261229-private') and not arg.is_symlink() and root.is_dir() and root.stat().st_mode&0o777==0o700,'PRIVATE_TARGET')
    targets=['source-attempt.json','source-ni.zip','source-schema-private.json','source-receipt.json']
    need(all(not (root/x).exists() and not (root/x).is_symlink() for x in targets),'FRESH_SINGLE_ATTEMPT')
    json_once(root/'source-attempt.json',{'started_utc':now(),'url':URL,'expected_bytes':SIZE,'expected_etag':ETAG,'expected_last_modified':LM,'attempt':1})
    receipt={'url':URL,'attempts':1,'redirects_allowed':0,'return_value_conversions':0}
    try:
        op=urllib.request.build_opener(NoRedirect())
        req=urllib.request.Request(URL,method='GET',headers={'Accept-Encoding':'identity','User-Agent':'DF-FR personal academic historical research'})
        with op.open(req,timeout=60) as r:
            receipt['http_status']=r.status
            need(r.status==200 and r.geturl()==URL,'RESPONSE_SCOPE')
            need(r.headers.get('Content-Length')==str(SIZE),'RESPONSE_LENGTH_PIN')
            need(r.headers.get('Content-Type')==CTYPE,'RESPONSE_TYPE_PIN')
            need(r.headers.get('Last-Modified')==LM,'RESPONSE_LAST_MODIFIED_PIN')
            need(r.headers.get('ETag')==ETAG,'RESPONSE_ETAG_PIN')
            need(r.headers.get('Content-Encoding') in (None,'identity'),'RESPONSE_ENCODING')
            raw=r.read(SIZE+1)
        need(len(raw)==SIZE and raw.startswith(b'PK\x03\x04'),'RAW_LENGTH_OR_SIGNATURE')
        write_once(root/'source-ni.zip',raw)
        receipt.update({'raw_sha256':digest(raw),'raw_bytes':len(raw)})
        meta=parse_prefix(raw)
        json_once(root/'source-schema-private.json',meta)
        receipt.update({'schema_sha256':digest((root/'source-schema-private.json').read_bytes()),'schema_status':'CAPTURED_PENDING_AUTHOR_SEMANTICS','result':'CAPTURED_PENDING_AUTHOR_SEMANTICS'})
    except Gate as e:
        receipt.update({'result':'HOLD','reason':str(e)})
    except urllib.error.HTTPError as e:
        receipt.update({'result':'HOLD','reason':'HTTP_ERROR_OR_REDIRECT','http_status':e.code})
    except (urllib.error.URLError,TimeoutError,OSError):
        receipt.update({'result':'HOLD','reason':'NETWORK_OR_IO'})
    receipt['completed_utc']=now()
    json_once(root/'source-receipt.json',receipt)
    print(json.dumps(receipt,sort_keys=True))
    return 0 if receipt['result']=='CAPTURED_PENDING_AUTHOR_SEMANTICS' else 1
if __name__=='__main__':
    try: sys.exit(main())
    except Gate as e:
        print(json.dumps({'result':'HOLD','reason':str(e),'return_value_conversions':0}));sys.exit(1)
