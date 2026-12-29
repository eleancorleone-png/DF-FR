"""One exact authorized academic historical ZIP capture. No value parsing or redistribution."""
import argparse, hashlib, json, os, urllib.request
from pathlib import Path
URL="https://mba.tuck.dartmouth.edu/pages/Faculty/ken.french/ftp_202412/Portfolios_Formed_on_D-P_CSV.zip"
P="aa3347fd5733c690e6c2778cf9b274aff203c82191d0b333f24b948b82763748"
EXPECTED=198099
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kw):return None
def main():
    p=argparse.ArgumentParser();p.add_argument("root",type=Path);a=p.parse_args();os.umask(0o077)
    root=a.root;assert root.is_dir() and not root.is_symlink()
    assert hashlib.sha256((root/"protocol-r2.json").read_bytes()).hexdigest()==P
    assert not (root/"private.zip").exists() and not (root/"capture.json").exists()
    op=urllib.request.build_opener(NoRedirect())
    with op.open(urllib.request.Request(URL,headers={"User-Agent":"DF-FR academic historical research"}),timeout=30) as r:
        meta={"status":r.status,"url":r.geturl(),"length":r.headers.get("Content-Length"),"last_modified":r.headers.get("Last-Modified"),"etag":r.headers.get("ETag"),"content_type":r.headers.get("Content-Type"),"date":r.headers.get("Date")}
        assert r.status==200 and r.geturl()==URL and meta["length"]==str(EXPECTED)
        assert meta["last_modified"]=="Thu, 22 May 2025 19:02:26 GMT" and meta["etag"]=='"9ea219f4ccbdb1:0"'
        assert meta["content_type"].split(";")[0].lower() in ("application/x-zip-compressed","application/zip")
        v=r.read(EXPECTED+1);assert len(v)==EXPECTED
    with (root/"private.zip").open("xb") as f:f.write(v);f.flush();os.fsync(f.fileno())
    sha=hashlib.sha256(v).hexdigest()
    assert hashlib.sha256((root/"private.zip").read_bytes()).hexdigest()==sha
    meta.update({"sha256":sha,"nbytes":len(v),"market_gets":1,"market_values_displayed":0,"scope":"ACADEMIC_HISTORICAL_SUMMARY_ONLY_RAW_PRIVATE"})
    with (root/"capture.json").open("x",encoding="utf-8") as f:json.dump(meta,f,sort_keys=True);f.write("\n");f.flush();os.fsync(f.fileno())
    print(json.dumps(meta,sort_keys=True))
if __name__=="__main__":
    try:main()
    except Exception as e:print(json.dumps({"status":"HOLD_NO_RETRY","reason_type":type(e).__name__}));raise SystemExit(2)
