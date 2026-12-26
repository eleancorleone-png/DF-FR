"""Independent receipt-to-projection oracle and CLI negative controls."""
import sys, pathlib, zipfile, json, hashlib, re, tempfile, shutil, subprocess, gzip, base64
from collections import Counter
from decimal import Decimal
from html.parser import HTMLParser
repo=pathlib.Path(sys.argv[1]).resolve()
base=pathlib.Path(sys.argv[2]);new=pathlib.Path(sys.argv[3])
def sha(b):return hashlib.sha256(b).hexdigest()
def load(path):return json.loads((repo/path).read_bytes())
with zipfile.ZipFile(base) as z, zipfile.ZipFile(new) as w:
    p=json.loads(w.read("r25-projection.json"));m=json.loads(w.read("manifest.json"))
    assert all(sha(w.read(n))==r["sha256"] and len(w.read(n))==r["bytes"] for n,r in m["assets"].items())
    assert all(sha((repo/s["path"]).read_bytes())==s["sha256"] for s in p["sources"].values())
    src=z.read("index.html").decode();out=w.read("index.html").decode()
    block=re.findall(r'<section class="card evidence fr037-break" id="r25-attention">.*?</section>',out,re.S)
    assert len(block)==1
    assert out.replace(block[0],"").replace('<p><a href="#r25-attention">查看 R25 研发证据与关注中心</a></p>',"")==src
    assert all(z.read(n)==w.read(n) for n in ("app.js","style.css"))
    class DOM(HTMLParser):
        def __init__(self):super().__init__();self.ids=[];self.risk=[];self.funding=[]
        def handle_starttag(self,t,attrs):
            a=dict(attrs)
            if "id" in a:self.ids.append(a["id"])
            if "data-risk-case-id" in a:self.risk.append(a["data-risk-case-id"])
            if "data-funding-mode" in a:self.funding.append(a["data-funding-mode"])
    d=DOM();d.feed(src);e=DOM();e.feed(out)
    assert e.risk==d.risk and len(e.risk)==156 and e.funding==d.funding and len(e.funding)==11 and len(e.ids)==len(set(e.ids)) and set(e.ids)==set(d.ids)|{"r25-attention"}
    assert len(re.findall(r'<article class="card">',block[0]))==5
    f=load("research/df-fr-r25-p2f-20261226/receipt-p2f.json")[1]
    b=load("research/df-fr-r25-p2g-20261226/receipt.json")["baseline"]
    h=load("research/df-fr-r25-p2h-20261226/receipt.json")
    q=json.loads(gzip.decompress(base64.b64decode((repo/"research/df-fr-r25-p3b-20261226/result.json.gz.b64").read_bytes())))
    assert p["precision_case"]["bars"]==f["n"]==100000 and p["precision_case"]["fills"]==f["metrics"]["fill_count"]==76
    assert p["precision_case"]["exhausted"]==b["zero_with_exhausted_depth"]==49899 and p["precision_case"]["last_fill_bar"]==b["last_fill_index"]+1
    assert Decimal(p["precision_case"]["native_seconds"])*10**9==f["run_case_elapsed_ns"]
    assert p["depth_change"]["constant_fills"]==h[0]["metrics"]["fill_count"]==2 and p["depth_change"]["changed_fills"]==h[1]["metrics"]["fill_count"]==6
    assert p["research_queue"]["counts"]==Counter(r["decision"]["action"] for r in q["baseline"])
    assert p["data"]["eligible_events"]==sum(r["strategy_eligible"] for r in load("research/df-fr-r25-d7-20261226/result1.json")["rows"])==0
    assert p["stage_a"]==p["real_historical_l2"]==p["g2"]=="HOLD" and p["live_dashboard"] is False
    assert all(text in block[0] for text in ("100,000","49,899","2→6","HOLD","不是合格策略","未批准执行"))
    assert all(s["commit"] in block[0] for s in p["sources"].values())
    output={"status":"PASS_INDEPENDENT_STATIC_AUDIT","original_risk_cards":len(e.risk),"original_funding_attributes":len(e.funding),"new_cards":5,"sources":len(p["sources"]),"unique_dom_ids":len(e.ids),"zip_sha256":sha(new.read_bytes()),"negative":[]}
    cli=pathlib.Path(__file__).with_name("build.py")
    def call(r,dest):
        return subprocess.run([sys.executable,"-I","-B",str(cli),str(r),str(dest)],capture_output=True,timeout=60)
    r=call(repo,new);assert r.returncode!=0 and b"DEST_EXISTS" in r.stderr and sha(new.read_bytes())==output["zip_sha256"];output["negative"].append("no_overwrite")
    with tempfile.TemporaryDirectory() as t:
        t=pathlib.Path(t);target=t/"no.zip";root=t/"repo"
        for s in p["sources"].values():
            path=root/s["path"];path.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(repo/s["path"],path)
        path=root/p["sources"]["D7"]["path"]; path.write_bytes(path.read_bytes()+b" ")
        r=call(root,target);assert r.returncode!=0 and b"PIN:" in r.stderr and not target.exists();output["negative"].append("changed_receipt")
        path.unlink()
        r=call(root,target);assert r.returncode!=0 and b"FileNotFoundError" in r.stderr and not target.exists();output["negative"].append("missing_receipt")
print(json.dumps(output,sort_keys=True))
