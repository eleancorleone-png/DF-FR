"""FKD first batch: two explicit, previously checked public historical sources.
No data output to stdout, no retries, no redirects. Private new file, bounded capture.
"""
import argparse, hashlib, json, os, urllib.request
from datetime import datetime, timezone
from pathlib import Path
SOURCES={
 "ac":("https://mba.tuck.dartmouth.edu/pages/Faculty/ken.french/ftp_202412/Portfolios_Formed_on_AC_CSV.zip", 4*1024*1024),
 "br":("https://www.tesourotransparente.gov.br/ckan/dataset/df56aa42-484a-4a59-8184-7676580c81e3/resource/796d2059-14e9-44e3-80c9-2d9e30b405c1/download/precotaxatesourodireto.csv", 22*1024*1024),
}
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,req,fp,code,msg,headers,newurl): return None
def main():
 p=argparse.ArgumentParser();p.add_argument("source",choices=tuple(SOURCES));p.add_argument("output",type=Path); a=p.parse_args()
 os.umask(0o077);root=a.output.parent
 if not root.is_dir() or root.is_symlink() or root.stat().st_mode&0o077 or a.output.exists(): raise ValueError("PRIVATE_FRESH_TARGET")
 uri,limit=SOURCES[a.source];started=datetime.now(timezone.utc).isoformat();op=urllib.request.build_opener(NoRedirect())
 req=urllib.request.Request(uri,headers={"Accept-Encoding":"identity","User-Agent":"DF-FR personal academic historical research"})
 with op.open(req,timeout=60) as r:
  if r.status!=200 or r.geturl()!=uri: raise ValueError("RESPONSE_SCOPE")
  declared=r.headers.get("Content-Length")
  if declared is not None and (not declared.isdecimal() or int(declared)>limit): raise ValueError("DECLARED_LIMIT")
  b=r.read(limit+1)
 if not 0<len(b)<=limit or (declared is not None and int(declared)!=len(b)): raise ValueError("ACTUAL_LENGTH")
 if a.source=="ac" and not b.startswith(b"PK"): raise ValueError("ZIP_MAGIC")
 with a.output.open("xb") as f:f.write(b);f.flush();os.fsync(f.fileno())
 sha=hashlib.sha256(b).hexdigest()
 if hashlib.sha256(a.output.read_bytes()).hexdigest()!=sha:raise ValueError("PRIVATE_READBACK")
 receipt={"source":a.source,"url":uri,"status":200,"started_utc":started,"finished_utc":datetime.now(timezone.utc).isoformat(),"bytes":len(b),"sha256":sha,"declared_length":declared,"market_value_conversions":0,"attempts":1,"redirects":0}
 print(json.dumps(receipt,sort_keys=True))
if __name__=="__main__":main()
