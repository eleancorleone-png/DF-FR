import urllib.request,urllib.error,json,pathlib,hashlib,os,sys
COMMIT="daffce81c119edda24ca19906467598bf972fc61"
ROOT=pathlib.Path(sys.argv[1])
FILES=[("README.md",2722,"e35c9ea77ba24212b0b4e5362d911529f7b481ad"),("BTCUSDT_funding_oi.csv",33958,"ae369fc6cb12512356e8eacb9328a8559473ed47"),("ETHUSDT_funding_oi.csv",34555,"2d33fbac0b6ee36962d62c103d6ddceac1b6feb5")]
CAP=128*1024
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):return None
o=urllib.request.build_opener(NoRedirect)
receipts=[]
for name,size,blob in FILES:
    url="https://raw.githubusercontent.com/powakadata/powakadata-crypto-funding-sample/"+COMMIT+"/"+name
    try:
        with o.open(urllib.request.Request(url,headers={"User-Agent":"DF-FR private research sample"}),timeout=25) as r:
            assert r.status==200
            b=r.read(CAP+1)
            if len(b)!=size or len(b)>CAP:raise ValueError("SIZE")
            if hashlib.sha1(("blob %d\0"%len(b)).encode()+b).hexdigest()!=blob:raise ValueError("GIT_BLOB")
        if name=="README.md":
            if b"Free sample provided for research and evaluation" not in b:raise ValueError("SAMPLE_PERMISSION")
        p=ROOT/name
        with p.open("xb") as f:f.write(b)
        receipts.append({"name":name,"http":200,"bytes":len(b),"git_blob_sha1":blob,"sha256":hashlib.sha256(b).hexdigest(),"status":"PRIVATE_FIXED_SAMPLE"})
    except Exception as e:
        receipts.append({"name":name,"status":"HOLD_STOP","error":type(e).__name__,"http":getattr(e,"code",None)})
        break
print(json.dumps({"source":"PowakaData publisher sample","commit":COMMIT,"objects":receipts,"raw_output":False,"paid":False,"source_rights":"PUBLISHER_RESEARCH_EVALUATION_ONLY_UPSTREAM_UNKNOWN"},sort_keys=True))
