from urllib.request import Request,urlopen,build_opener,HTTPRedirectHandler
from urllib.error import HTTPError,URLError
from urllib.parse import urlsplit
import pathlib,json,hashlib,time,os,sys
P=pathlib.Path(sys.argv[1]).resolve()
URL="https://api.cryptohftdata.com/v1/download?file=binance_futures/2026-12-04/23/BTCUSDT_orderbook.parquet"
CAP=128*1024**2
class SafeRedirect(HTTPRedirectHandler):
 max_redirections=3
 def redirect_request(self,req,fp,code,msg,headers,newurl):
  u=urlsplit(newurl)
  if u.scheme!='https' or not u.hostname: raise ValueError('UNSAFE_REDIRECT')
  return super().redirect_request(req,fp,code,msg,headers,newurl)
def main():
 t=time.monotonic();out=P/"private-sample.bin";n=0
 result={"source":"CryptoHFTData","object":"Binance USD-M pin-restoration BTCUSDT stress-hour orderbook sample","bytes_cap":CAP,"requested_objects":1,"raw_output_to_chat":False,"raw_public_archive":False}
 try:
  with build_opener(SafeRedirect).open(Request(URL,headers={"Accept":"application/octet-stream","User-Agent":"DF-FR private research sample"}),timeout=45) as r:
   result["http_status"]=r.status
   length=r.headers.get("Content-Length");result["advertised_bytes"]=int(length) if length and length.isdecimal() else None
   if length and length.isdecimal() and int(length)>CAP:
    result["status"]="HOLD_SIZE_CAP";return result
   if r.status!=200:result["status"]="HOLD_HTTP";return result
   h=hashlib.sha256()
   with open(out,"xb",opener=lambda p,f:os.open(p,f,0o600)) as f:
    while True:
     b=r.read(1024*1024)
     if not b:break
     n+=len(b)
     if n>CAP or time.monotonic()-t>120:raise ValueError("CAP_OR_TIMEOUT")
     h.update(b);f.write(b)
   with open(out,"rb") as f:magic=f.read(4)
   result.update(bytes=n,sha256=h.hexdigest(),format="PARQUET" if magic==b"PAR1" else "ZSTD" if magic==b"\x28\xb5\x2f\xfd" else "UNKNOWN")
   if result["format"]=="UNKNOWN":out.unlink();result["status"]="HOLD_FORMAT"
   else:result["status"]="PRIVATE_SAMPLE_RETRIEVED_PROVISIONAL"
 except HTTPError as e:
  result.update(status="HOLD_HTTP",http_status=e.code)
 except (URLError,TimeoutError,OSError,ValueError) as e:
  result.update(status="HOLD_TRANSPORT_OR_CAP",reason=type(e).__name__)
  if out.exists():out.unlink()
 return result
print(json.dumps(main(),sort_keys=True))
