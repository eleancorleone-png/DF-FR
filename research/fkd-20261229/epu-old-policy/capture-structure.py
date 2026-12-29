"""Single old EPU ZIP acquisition; no return data, no EPU conversion."""
import hashlib,io,json,os,urllib.request,zipfile
from pathlib import Path
from datetime import datetime,timezone
URI="https://www.policyuncertainty.com/media/US_EPU_Version1.zip"
SIZE=138933
ETAG='"69a0a26-21eb5-5c1f445a25200"'
LAST="Mon, 10 May 2021 06:56:08 GMT"
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,req,fp,code,msg,headers,newurl):return None
def main():
 os.umask(0o077);p=Path(__file__).resolve().parent
 if p.stat().st_mode&0o077 or (p/"source-epu.zip").exists():raise ValueError("PRIVATE_FRESH_TARGET")
 start=datetime.now(timezone.utc).isoformat()
 req=urllib.request.Request(URI,headers={"Accept-Encoding":"identity","User-Agent":"DF-FR personal academic historical research"})
 with urllib.request.build_opener(NoRedirect()).open(req,timeout=30) as r:
  if r.status!=200 or r.geturl()!=URI or r.headers.get("Content-Length")!=str(SIZE) or r.headers.get("Last-Modified")!=LAST or r.headers.get("ETag")!=ETAG:raise ValueError("SOURCE_METADATA_CHANGED")
  b=r.read(1048577)
 if len(b)!=SIZE or not b.startswith(b"PK"):raise ValueError("SOURCE_LENGTH_OR_MAGIC")
 with (p/"source-epu.zip").open("xb") as f:f.write(b);f.flush();os.fsync(f.fileno())
 h=hashlib.sha256(b).hexdigest()
 if hashlib.sha256((p/"source-epu.zip").read_bytes()).hexdigest()!=h:raise ValueError("READBACK")
 with zipfile.ZipFile(io.BytesIO(b)) as z:
  i=z.infolist()
  if not 1<=len(i)<=20 or sum(x.file_size for x in i)>16777216 or any(x.flag_bits&1 or x.filename.startswith(("/",chr(92))) or ".." in Path(x.filename).parts for x in i):raise ValueError("ARCHIVE_LAYOUT")
  out=[{"name":x.filename,"bytes":x.file_size,"compressed_bytes":x.compress_size,"crc32":f"{x.CRC:08x}"} for x in i]
 o={"url":URI,"status":200,"size":len(b),"sha256":h,"last_modified":LAST,"etag":ETAG,"start_utc":start,"finish_utc":datetime.now(timezone.utc).isoformat(),"members":out,"source_gets":1,"value_conversions":0,"return_reads":0,"status_note":"ZIP_DIRECTORY_ONLY; SHEET/CSV STRUCTURE AND DATES NOT_VERIFIED"}
 s=json.dumps(o,sort_keys=True,separators=(",",":")).encode()
 with (p/"capture-metadata.json").open("xb") as f:f.write(s);f.flush();os.fsync(f.fileno())
 print(json.dumps({"metadata_sha256":hashlib.sha256(s).hexdigest(),"receipt":o},sort_keys=True))
if __name__=="__main__":main()
