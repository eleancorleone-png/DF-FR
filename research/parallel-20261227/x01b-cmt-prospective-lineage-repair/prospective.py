"""X01b Treasury CMT prospective reference-change research. Default control is offline."""
import argparse, datetime as dt, hashlib, json, os, random, sqlite3, statistics, ssl, sys
from fractions import Fraction as Q
from pathlib import Path
from zoneinfo import ZoneInfo
import urllib.request as U
from cmt_curve import parse, Hold, need, NoRedirect, MAX
UTC=dt.timezone.utc
ET=ZoneInfo("America/New_York")
START=dt.date(2027,1,4); END=dt.date(2027,5,31)
PARSER_SHA="41575449ac7a6011a318435f8bce214c2ced7cea131b7a4544ee61b3d335e747"
BASE="https://home.treasury.gov/resource-center/data-chart-center/interest-rates/pages/xml?data=daily_treasury_yield_curve&field_tdr_date_value_month="
THRESHOLD=Q(1,2)
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False)
def now():return dt.datetime.now(UTC)
def date(s):return dt.date.fromisoformat(s)
def nextday(d):
    d+=dt.timedelta(days=1)
    while d.weekday()>4:d+=dt.timedelta(days=1)
    return d
def prevday(d):
    d-=dt.timedelta(days=1)
    while d.weekday()>4:d-=dt.timedelta(days=1)
    return d
def valid(d):return START<=d<=END and d.weekday()<5
def slot(d,s):return dt.datetime.combine(d+dt.timedelta(days=1),dt.time(0 if s==1 else 6,30),UTC)
def cutoff(d):return dt.datetime.combine(d,dt.time(12),ET).astimezone(UTC)
def in_slot(d,s,t):return slot(d,s)<=t<slot(d,s)+dt.timedelta(minutes=30)
def url(d):return BASE+d.strftime("%Y%m")
def open_db(p,readonly=False):
    need(p.name=='x01b-private.sqlite' and p.parent.is_dir() and not p.parent.is_symlink() and not p.parent.stat().st_mode&0o077,'DB_SCOPE')
    need(not p.is_symlink(),"DB_SYMLINK")
    if p.exists():need(p.is_file() and not p.stat().st_mode&0o077,"DB_NOT_PRIVATE")
    else:
        need(not readonly,'DB_MISSING')
        need(p.parent.is_dir() and not p.parent.is_symlink() and not p.parent.stat().st_mode&0o077,"PARENT_NOT_PRIVATE")
        fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
    if readonly:
        c=sqlite3.connect(p.resolve().as_uri()+"?mode=ro",uri=True);c.row_factory=sqlite3.Row;return c
    c=sqlite3.connect(p);c.execute("PRAGMA journal_mode=DELETE");c.execute("PRAGMA synchronous=FULL");return init(c)
def init(c):
    c.row_factory=sqlite3.Row
    c.executescript("""
    CREATE TABLE IF NOT EXISTS attempt(day TEXT, slot INTEGER, start TEXT NOT NULL, end TEXT, status TEXT NOT NULL, raw BLOB, raw_sha TEXT, meta TEXT, PRIMARY KEY(day,slot));
    CREATE TABLE IF NOT EXISTS observation(day TEXT PRIMARY KEY, observed TEXT NOT NULL, raw_sha TEXT NOT NULL, a TEXT NOT NULL,b TEXT NOT NULL,c TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS forecast(target TEXT PRIMARY KEY, origin TEXT NOT NULL, locked TEXT NOT NULL, payload TEXT NOT NULL, digest TEXT NOT NULL, commit_seen TEXT);
    CREATE TABLE IF NOT EXISTS revision(observed_day TEXT, response_day TEXT, slot INTEGER, raw_sha TEXT, PRIMARY KEY(observed_day,response_day,slot));
    """);return c
def claim(c,d,s,t):
    need(valid(d) and s in (1,2) and in_slot(d,s,t),"SCHEDULE_WINDOW")
    with c:
        c.execute("BEGIN IMMEDIATE")
        if s==2:
            r=c.execute("SELECT status FROM attempt WHERE day=? AND slot=1",(str(d),)).fetchone()
            need(r is not None and r[0]=="MISSING","NO_FALLBACK")
        need(c.execute("SELECT 1 FROM attempt WHERE day=? AND slot=?",(str(d),s)).fetchone() is None,"ALREADY_CLAIMED")
        c.execute("INSERT INTO attempt(day,slot,start,status) VALUES(?,?,?,?)",(str(d),s,t.isoformat(),"CLAIMED"))
def obs(c,d):
    r=c.execute("SELECT a,b,c FROM observation WHERE day=?",(str(d),)).fetchone()
    return tuple(map(Q,r)) if r else None
def change(c,d):
    a=obs(c,prevday(d));b=obs(c,d)
    return tuple(abs(x-y) for x,y in zip(a,b)) if a and b else None
def observation_input(c,d,t):
    r=c.execute("SELECT * FROM observation WHERE day=?",(str(d),)).fetchone()
    if r is None:return None
    seen=dt.datetime.fromisoformat(r["observed"])
    if seen>t:return None
    return {"day":r["day"],"observed_utc":r["observed"],"raw_sha256":r["raw_sha"],"bp":[r[k] for k in ("a","b","c")]}
def mature_input(c,d,t):
    prior=observation_input(c,prevday(d),t);current=observation_input(c,d,t)
    if prior is None or current is None:return None
    delta=[str(abs(Q(a)-Q(b))) for a,b in zip(prior["bp"],current["bp"])]
    return {"prior":prior,"current":current,"absolute_delta_bp":delta}
def reconstruct(c,d,t):
    target=nextday(d)
    if not valid(target) or t>=cutoff(target):return None
    cur=mature_input(c,d,t)
    if cur is None:return None
    ds=[date(r[0]) for r in c.execute("SELECT day FROM observation WHERE day<=? ORDER BY day DESC",(str(d),))]
    lineage=[]
    for k in ds:
        row=mature_input(c,k,t)
        if row is not None:lineage.append(row)
        if len(lineage)==20:break
    if len(lineage)!=20:return None
    need(lineage[0]==cur,"CURRENT_NOT_MATURE_HEAD")
    vals=list(map(Q,cur["absolute_delta_bp"]))
    return {"target":str(target),"origin":str(d),"locked_utc":t.isoformat(),"F":str((5*vals[0]+3*vals[2])/8),"P":str(vals[1]),"M":str(statistics.median(Q(x["absolute_delta_bp"][1]) for x in lineage)),"mature":20,"lineage":lineage,"lineage_sha256":sha(canon(lineage).encode())}
def lock(c,d,t):
    target=nextday(d)
    if obs(c,target):return False
    row=reconstruct(c,d,t)
    if row is None:return False
    payload=canon(row)
    c.execute("INSERT INTO forecast(target,origin,locked,payload,digest) VALUES(?,?,?,?,?)",(str(target),str(d),t.isoformat(),payload,sha(payload.encode())))
    return True
def monthly_rows(body,d):
    rows,_=parse(body,d.year,False)
    from cmt_curve import X,A,M,D,one
    root=X.fromstring(body)
    labels=[date(one(one(one(e,A+"content"),M+"properties"),D+"NEW_DATE").text.strip()[:10]) for e in root.findall(A+"entry")]
    need(all(k.month==d.month and k<=d for k in labels),"MONTH_OR_FUTURE_ROW")
    return rows,labels
def finish(c,d,s,t,body,meta):
    r=c.execute("SELECT status,start FROM attempt WHERE day=? AND slot=?",(str(d),s)).fetchone()
    need(r is not None and r["status"]=="CLAIMED","CLAIM_REQUIRED")
    status="ERROR";rows={};digest=sha(body) if body is not None else None
    if t<dt.datetime.fromisoformat(r["start"]) or not in_slot(d,s,t):status="LATE"
    elif body is not None and meta.get("http_status")==200:
        try:
            rows,labels=monthly_rows(body,d)
            status="OBSERVED" if d in rows else ("INCOMPLETE" if d in labels else "MISSING")
        except Exception:status="SCHEMA_HOLD";rows={}
    with c:
        c.execute("BEGIN IMMEDIATE")
        n=c.execute("UPDATE attempt SET end=?,status=?,raw=?,raw_sha=?,meta=? WHERE day=? AND slot=? AND status='CLAIMED'",(t.isoformat(),status,body,digest,canon(meta),str(d),s)).rowcount
        need(n==1,"ATTEMPT_ALREADY_FINAL")
        if status in ("OBSERVED","MISSING","INCOMPLETE"):
            for k,v in rows.items():
                if valid(k) and k<d and obs(c,k) is not None and obs(c,k)!=v:
                    c.execute("INSERT INTO revision VALUES(?,?,?,?)",(str(k),str(d),s,digest))
            if status=="OBSERVED":
                need(obs(c,d) is None,"OBSERVATION_ALREADY_LOCKED")
                c.execute("INSERT INTO observation VALUES(?,?,?,?,?,?)",(str(d),t.isoformat(),digest,*map(str,rows[d])))
                # Lock time uses a fresh actual clock on live execution. In offline controls the supplied clock is synthetic.
                lock_time=now() if meta.get("live") else t
                if lock_time>=t:lock(c,d,lock_time)
    if status=="OBSERVED":
        ack=now() if meta.get("live") else t
        with c:
            target=nextday(d)
            if ack<cutoff(target):c.execute("UPDATE forecast SET commit_seen=? WHERE target=? AND origin=? AND commit_seen IS NULL",(ack.isoformat(),str(target),str(d)))
    return status
def receive(d):
    u=url(d);meta={"url":u,"live":True}
    try:
        op=U.build_opener(NoRedirect(),U.HTTPSHandler(context=ssl.create_default_context()))
        req=U.Request(u,headers={"Accept":"application/atom+xml, application/xml, text/xml","Accept-Encoding":"identity","User-Agent":"DF-FR-research-reference/1.0"},method="GET")
        with op.open(req,timeout=30) as resp:
            meta.update(http_status=resp.status,content_type=resp.headers.get_content_type(),http_date=resp.headers.get("Date"),etag=resp.headers.get("ETag"),last_modified=resp.headers.get("Last-Modified"))
            need(resp.status==200 and resp.geturl()==u,"HTTP_DESTINATION")
            need(meta["content_type"] in ("application/atom+xml","application/xml","text/xml") and resp.headers.get("Content-Encoding","identity").lower()=="identity","HTTP_CONTENT")
            b=resp.read(MAX+1);need(len(b)<=MAX,"BODY_LIMIT")
            cl=resp.headers.get("Content-Length")
            if cl is not None:need(cl.isdigit() and int(cl)==len(b),"BODY_LENGTH")
            return b,meta
    except Exception as exc:
        meta["error"]=type(exc).__name__
        if hasattr(exc,"code"):meta["http_status"]=exc.code
        return None,meta
def audit_observations(c):
    for r in c.execute("SELECT raw,raw_sha FROM attempt WHERE raw IS NOT NULL"):
        need(sha(r["raw"])==r["raw_sha"],"RAW_RECEIPT_PIN")
    linked=set()
    for r in c.execute("SELECT * FROM attempt WHERE status='OBSERVED' ORDER BY day,slot"):
        d=date(r["day"]);s=r["slot"]
        begin=dt.datetime.fromisoformat(r["start"]);end=dt.datetime.fromisoformat(r["end"])
        need(valid(d) and s in (1,2) and in_slot(d,s,begin) and in_slot(d,s,end) and begin<=end,"OBSERVATION_WINDOW")
        if s==2:
            old=c.execute("SELECT * FROM attempt WHERE day=? AND slot=1",(str(d),)).fetchone()
            need(old is not None and old["status"]=="MISSING" and old["raw"] is not None,"FALLBACK_LINEAGE")
            a=dt.datetime.fromisoformat(old["start"]);b=dt.datetime.fromisoformat(old["end"])
            rr,ll=monthly_rows(old["raw"],d)
            need(in_slot(d,1,a) and in_slot(d,1,b) and a<=b and json.loads(old["meta"]).get("http_status")==200 and d not in ll,"FALLBACK_NOT_MISSING")
        meta=json.loads(r["meta"])
        need(meta.get("http_status")==200 and r["raw"] is not None,"OBSERVATION_HTTP")
        if meta.get("live"):need(meta.get("url")==url(d),"OBSERVATION_URL")
        rows,_=monthly_rows(r["raw"],d)
        v=c.execute("SELECT * FROM observation WHERE day=?",(str(d),)).fetchone()
        need(v is not None and str(d) not in linked and d in rows,"OBSERVATION_MISSING_OR_DUPLICATE")
        need(v["raw_sha"]==r["raw_sha"] and v["observed"]==r["end"] and tuple(v[k] for k in ("a","b","c"))==tuple(map(str,rows[d])),"OBSERVATION_BINDING")
        linked.add(str(d))
    need(linked=={r[0] for r in c.execute("SELECT day FROM observation")},"OBSERVATION_ORPHAN")
    return len(linked)
def score(c,t):
    need(t>=slot(END,2)+dt.timedelta(minutes=30),"SCORE_TOO_EARLY")
    audited=audit_observations(c)
    pairs=[];forecast_audited=0;unack=0
    for r in c.execute("SELECT * FROM forecast ORDER BY target"):
        p=json.loads(r["payload"]);d=date(r["target"]);o=date(r["origin"]);locked=dt.datetime.fromisoformat(r["locked"])
        need(valid(o) and nextday(o)==d and sha(r["payload"].encode())==r["digest"],"FORECAST_PIN")
        expected=reconstruct(c,o,locked)
        need(expected is not None and canon(expected)==r["payload"],"FORECAST_INPUT_LINEAGE")
        forecast_audited+=1
        if r["commit_seen"] is None:unack+=1;continue
        ack=dt.datetime.fromisoformat(r["commit_seen"])
        need(locked<=ack<cutoff(d),"FORECAST_COMMIT_WINDOW")
        y=change(c,d)
        if y is not None:
            rr=c.execute("SELECT observed FROM observation WHERE day=?",(str(d),)).fetchone()
            need(dt.datetime.fromisoformat(rr[0])>ack,"TARGET_PREEXPOSED")
            f,pv,m=(abs(y[1]-Q(p[k])) for k in ("F","P","M"));pairs.append((d,f,pv,m))
    coverage={"observation_raw_bindings_verified":audited,"forecast_lineages_verified":forecast_audited,"unacknowledged_excluded":unack,"common_n":len(pairs),"forecast_count":c.execute("SELECT count(*) FROM forecast").fetchone()[0],"observation_count":c.execute("SELECT count(*) FROM observation").fetchone()[0],"revision_count":c.execute("SELECT count(*) FROM revision").fetchone()[0],"attempt_status":dict(c.execute("SELECT status,count(*) FROM attempt GROUP BY status"))}
    weeks={}
    for d,*xs in pairs:weeks.setdefault(d-dt.timedelta(days=d.weekday()),[]).append(xs)
    coverage["weeks_with_valid"]=len(weeks)
    if len(pairs)<60 or len(weeks)<12:return {"status":"HOLD_INSUFFICIENT_COVERAGE",**coverage}
    def boot(width):
        first=START-dt.timedelta(days=START.weekday());last=END-dt.timedelta(days=END.weekday())
        dates=[first+dt.timedelta(weeks=i) for i in range((last-first).days//7+1)]
        blocks=[[x for k in dates[i:i+width] for x in weeks.get(k,[])] for i in range(0,len(dates),width)]
        rng=random.Random(20270104+width);draws=[[],[]]
        for _ in range(2000):
            draw=[x for _ in blocks for x in blocks[rng.randrange(len(blocks))]]
            if not draw:continue
            for j in range(2):draws[j].append(sum(x[j+1]-x[0] for x in draw)/len(draw))
        need(all(len(a)>=1900 for a in draws),"BOOTSTRAP_EMPTY")
        return [[str(sorted(a)[int((len(a)-1)*q)]) for q in (.025,.975)] for a in draws]
    ci=boot(1);point=[sum(x[j+2]-x[1] for x in pairs)/len(pairs) for j in range(2)]
    verdict="SUPPORTED_SCOPED" if all(Q(x[0])>=THRESHOLD for x in ci) else ("NOT_SUPPORTED_AT_MATERIAL_THRESHOLD" if any(Q(x[1])<THRESHOLD for x in ci) else "UNRESOLVED")
    return {"status":verdict,**coverage,"mae_bp":[str(sum(x[j] for x in pairs)/len(pairs)) for j in (1,2,3)],"improvement_bp":list(map(str,point)),"week_ci":ci,"two_week_sensitivity":boot(2),"scope":"prospective reference volatility proxy; no execution, no strategy qualification"}
def main():
    os.umask(0o077)
    a=argparse.ArgumentParser();a.add_argument("action",choices=("capture","score"));a.add_argument("--db",type=Path,required=True);a.add_argument("--day",type=date);a.add_argument("--slot",type=int,choices=(1,2));args=a.parse_args()
    import cmt_curve
    need(sha(Path(cmt_curve.__file__).read_bytes())==PARSER_SHA,"PARSER_PIN")
    if args.action=="capture":
        t=now();need(args.day is not None and args.slot is not None and valid(args.day) and in_slot(args.day,args.slot,t),"SLOT_REQUIRED");c=open_db(args.db);claim(c,args.day,args.slot,t)
        body,meta=receive(args.day);status=finish(c,args.day,args.slot,now(),body,meta)
        print(canon({"status":status,"day":str(args.day),"slot":args.slot,"actual_get_attempts":1}))
    else:
        need(now()>=slot(END,2)+dt.timedelta(minutes=30),"SCORE_TOO_EARLY");c=open_db(args.db,True);print(canon(score(c,now())))
if __name__=="__main__":
    try:main()
    except Exception as e:print(canon({"status":"HOLD","reason":str(e) if isinstance(e,Hold) else type(e).__name__}));raise SystemExit(2)
