#!/usr/bin/env python3
"""C5-R1 exact artificial profiles -> closed authoritative DB -> research-only readback.
No real orders, external input, credentials, network or actual market. No original DB access.
"""
import argparse,datetime as dt,hashlib,json,os,re,shutil,sqlite3,stat,subprocess,sys,time
from pathlib import Path
RUN="DF-FR-C5-R1-20261228"
BASE="c8ebe28abd923d0e8e39fd39195a287b247b1d6d"
BUNDLE_PIN="aca591c5c7cd810bd2e28f399aab51fd9bae6013b5d8a34501c1e919f1809579"
PINS={"pool/df_fr_c/__init__.py":"7636852efef05ff990a677fc9b9bfac875082420f38e0f69377d73f697ff12ea","pool/df_fr_c/ledger_mock.py":"40ef50a3f2ffee749f4566e6cd004871ba11345c94c18609c0b90ee3e8f5d2cc","pool/df_fr_c/ledger_oracle.py":"dff91a1b398769d66a5a10044ae548fdaf97b9d2bbf1cf880d85623e98b623c1","pool/df_fr_c/mock_contract.py":"0326ceb95475bf278c1e1b129e3a5ab7ecd456915b31eeb9d250c1a25c647824","pool/df_fr_c/pool_attribution.py":"4b9be257c676116bc80e716bea1f4b0244e75a11502b2e5f97bd40942e0f24c5","pool/df_fr_c/attribution_oracle.py":"49257ce40f1918ffae5bb0f0fab885c481f94a2c40468215e15301000c3a1869","unknown/df_fr_c/__init__.py":"7636852efef05ff990a677fc9b9bfac875082420f38e0f69377d73f697ff12ea","unknown/df_fr_c/ledger_mock.py":"6d8b5b3eb0d5c8f815df2f7fe91b2b5c06c3ec83c9921dc3717584f1c134a749","unknown/df_fr_c/ledger_oracle.py":"dff91a1b398769d66a5a10044ae548fdaf97b9d2bbf1cf880d85623e98b623c1","unknown/df_fr_c/mock_contract.py":"7dc0c286717269d087608aff2980124660f60c8a88107f7035311969fdeab2f3","unknown/df_fr_c/unknown_effect.py":"b6acf5d14f9db8e0c4cefdbaed9651df9aab8ff76e5a8d91a93782981d272edd","unknown/df_fr_c/unknown_effect_oracle.py":"97768c224a9ff2a59c31fef999fb48a2176b3e2721acb406f1dcdc0324cd23eb"}
PROFILES={
    "pool":{"module":"pool_attribution","ref":"fa7588426406115500df9a1231461ee2faac6b91","scope":"STAGE_C_FIXED_ARTIFICIAL_POOL_ATTRIBUTION_ONLY","app":0x44464341},
    "unknown":{"module":"unknown_effect","ref":"dcb84cf889bffda877127a62825a36e154de008d","scope":"STAGE_C_FIXED_ARTIFICIAL_UNKNOWN_EXACT_EFFECT_ONLY","app":0x44464355}}
SNAPS={"pool-final":("pool",9,"pool.sqlite"),"unknown-waiting":("unknown",4,"unknown-waiting.sqlite"),"unknown-postcommit":("unknown",5,"unknown-postcommit.sqlite"),"unknown-final":("unknown",7,"unknown.sqlite")}
# Literal independent existing fixture outcomes; no calls to ledger or risk kernel here.
EXPECTED={
    "pool-final":{"facts":9,"events":4,"postings":16,"cash":921,"holding":3,"remaining":3,"reserve":78,"fee":4,"state":"HOLD_EXTERNAL_UNKNOWN","unknown":True},
    "unknown-waiting":{"facts":4,"events":1,"postings":4,"cash":1000,"holding":0,"remaining":3,"reserve":78,"fee":0,"state":"UNKNOWN_CANCEL","unknown":True},
    "unknown-postcommit":{"facts":5,"events":2,"postings":9,"cash":949,"holding":2,"remaining":1,"reserve":26,"fee":1,"state":"PARTIAL_UNKNOWN_REMAINDER","unknown":True},
    "unknown-final":{"facts":7,"events":2,"postings":9,"cash":949,"holding":2,"remaining":0,"reserve":0,"fee":1,"state":"CONFIRMED_CANCELLED_REMAINDER","unknown":False}}
LINKS={"pool":[["A01","L01"],["A02",None],["A03","L02"],["A04",None],["A05",None],["A06","L03"],["A07",None],["A08",None],["A09","L04"]],
       "unknown":[["Q01","L01"],["Q02",None],["Q03",None],["Q04",None],["Q05","L02"],["Q06",None],["Q07",None]]}
STATUS={"pool":["OPENING_LINKED","FIXED_V1_RESERVE","CONFIRMED_V1_PARTIAL","VERSION_ACTIVATION_NO_ECONOMIC_EFFECT","FIXED_V2_RESERVE","CONFIRMED_OWNER_EXTERNAL_LINKED","REFUSED_ACCOUNT_AGGREGATE_RISK","UNCONFIRMED_EXTERNAL_HOLD","CONFIRMED_UNATTRIBUTED_FEE_LINKED"],
        "unknown":["OPENING_LINKED","UNKNOWN_INTENT_RECORDED","CANCEL_ACK_UNKNOWN","REFUSED_NEW_RISK_UNKNOWN","CONFIRMED_LATE_PARTIAL_LINKED","REFUSED_NEW_RISK_UNKNOWN","CONFIRMED_CANCEL_NO_EFFECT"]}
SCOPES={"source_scope":"MOCK_NO_FUNDS","qualification":"NOT_EVALUATED","esa_granted":False,"task_admission":False,"registry_admission":False,"real_execution_authorized":False,"real_orders":0,"real_funds":False,"external_dispatches":0,"actual_market":False,"actual_execution_feedback":"NOT_RUN","actual_fees":None,"actual_fill_quantity":None,"actual_cost_comparison":None,"source_fact_time":"UNKNOWN","source_currentness":"UNKNOWN"}

def need(x,s):
    if not x:raise ValueError(s)
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(o):return json.dumps(o,sort_keys=True,separators=(",",":"),allow_nan=False).encode("ascii")
def enc(o):return canonical(o)+b"\n"
def utc():return dt.datetime.now(dt.timezone.utc).isoformat()
def hashobj(o):return sha(canonical(o))
def zero_int(v):return type(v) is int and v==0
def validpin(s):return type(s) is str and re.fullmatch("[a-f0-9]{64}",s) is not None
def write_new(p,b):
    fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"wb") as f:f.write(b);f.flush();os.fsync(f.fileno())
    need(p.read_bytes()==b,"READBACK")
def rootcheck(r):
    need(r.is_dir() and not r.is_symlink() and stat.S_IMODE(r.stat().st_mode)==0o700,"PRIVATE_ROOT")
def snap(p):
    st=p.lstat();need(stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode)==0o600 and st.st_size<=4*1024*1024 and not any(Path(str(p)+x).exists() for x in ("-wal","-shm","-journal")),"CLOSED_DB")
    b=p.read_bytes();need(len(b)==st.st_size,"CLOSED_DB_LENGTH");return sha(b)
def fixture_pins(root,kind):
    d=root/"source"/kind/"df_fr_c"
    exp={k.split("/")[-1]:v for k,v in PINS.items() if k.startswith(kind+"/")}
    need(d.is_dir() and not d.is_symlink() and {p.name for p in d.iterdir()}==set(exp),"FIXTURE_FILES")
    need(all(p.is_file() and not p.is_symlink() and sha(p.read_bytes())==exp[p.name] for p in d.iterdir()),"FIXTURE_SOURCE_PIN")
    return hashobj(exp)
def fixed_source(root):
    b=(Path(__file__).resolve().parent/"fixture-source-bundle.json").read_bytes()
    need(sha(b)==BUNDLE_PIN,"BUNDLE_PIN")
    doc=json.loads(b);need(doc["base_ref"]==BASE and set(doc["files"])==set(PINS),"BUNDLE_SCHEMA")
    (root/"source").mkdir(mode=0o700)
    for k,v in doc["files"].items():
        raw=v["content"].encode("utf-8");need(sha(raw)==v["sha256"]==PINS[k] and len(raw)==v["bytes"],"BUNDLE_FILE_PIN")
        p=root/"source"/k;p.parent.mkdir(mode=0o700,parents=True,exist_ok=True);write_new(p,raw)
    for kind in PROFILES:fixture_pins(root,kind)
def source_path(root,label,restored=False):
    need(label in SNAPS,"SNAPSHOT_LABEL")
    return (root/"recovery"/(label+".sqlite")) if restored else (root/SNAPS[label][2])
def read_closed(root,label,pin,restored):
    rootcheck(root);kind,n,_=SNAPS[label];p=source_path(root,label,restored)
    fp=fixture_pins(root,kind);need(validpin(pin) and snap(p)==pin,"SNAPSHOT_PIN")
    sys.path.insert(0,str(root/"source"/kind))
    if kind=="pool":
        from df_fr_c import pool_attribution as profile
    else:
        from df_fr_c import unknown_effect as profile
    from df_fr_c.mock_contract import transaction
    # The existing profile's fixed reconciliation/independent oracle, not another economic engine.
    summary=profile.reconcile(p)
    with transaction(p,profile.APP,"ro") as db:
        profile.audit(db)
        f=[]
        for seq,sid,body,h,receipt,linked in db.execute("SELECT seq,source_id,payload,payload_sha256,receipt,linked_event FROM source_facts ORDER BY seq"):
            f.append({"seq":seq,"source_id":sid,"payload":json.loads(body),"payload_sha256":h,"receipt":json.loads(receipt),"linked_event":linked})
        e=[]
        for seq,eid,body,h,receipt in db.execute("SELECT seq,event_id,payload,payload_sha256,receipt FROM events ORDER BY seq"):
            e.append({"seq":seq,"event_id":eid,"payload":json.loads(body),"payload_sha256":h,"receipt":json.loads(receipt)})
        posts=[list(x) for x in db.execute("SELECT event_id,ordinal,mock_account,unit,delta FROM postings ORDER BY event_id,ordinal")]
        balances=[list(x) for x in db.execute("SELECT mock_account,unit,amount FROM balances WHERE amount!=0 ORDER BY mock_account,unit")]
        need(db.execute("PRAGMA integrity_check").fetchone()[0]=="ok" and not db.execute("PRAGMA foreign_key_check").fetchall(),"INTEGRITY")
    need(len(f)==n and snap(p)==pin and fixture_pins(root,kind)==fp,"READ_ONLY_SOURCE")
    body={"schema":"DF-FR.C5.R1.MOCK_FEEDBACK.v1","run_id":RUN,"partition":kind,"snapshot":label,"revision":n,"source_db_sha256":pin,
        "source_profile_ref":PROFILES[kind]["ref"],"source_package_sha256":fp,"profile_scope":PROFILES[kind]["scope"],
        "profile_app":PROFILES[kind]["app"],"scope":SCOPES,"summary":summary,"source_facts":f,"events":e,"postings":posts,
        "balances":balances,"unit_scale":{"PAPER":2,"COUPON":3,"STAMP":4},"qualification_reference":"NONE_MOCK_ONLY"}
    validate_body(body)
    return {"evidence":body,"evidence_sha256":hashobj(body),"observer_read_at":utc(),"observer_state":"CLOSED_LOCAL_READ_COMPLETED","source_fact_time":"UNKNOWN"}
def evidence_key(b):
    return hashobj([b["run_id"],b["partition"],b["snapshot"],b["revision"]])
def validate_body(b):
    need(set(b)=={"schema","run_id","partition","snapshot","revision","source_db_sha256","source_profile_ref","source_package_sha256","profile_scope","profile_app","scope","summary","source_facts","events","postings","balances","unit_scale","qualification_reference"},"FEEDBACK_FIELDS")
    label=b["snapshot"];need(label in SNAPS,"SNAPSHOT_LABEL")
    kind,n,_=SNAPS[label];p=PROFILES[kind];ex=EXPECTED[label]
    ep=hashobj({k.split("/")[-1]:v for k,v in PINS.items() if k.startswith(kind+"/")})
    need(b["schema"]=="DF-FR.C5.R1.MOCK_FEEDBACK.v1" and b["run_id"]==RUN and b["partition"]==kind and b["revision"]==n and b["source_profile_ref"]==p["ref"] and b["source_package_sha256"]==ep and b["profile_scope"]==p["scope"] and b["profile_app"]==p["app"] and validpin(b["source_db_sha256"]) and canonical(b["scope"])==canonical(SCOPES) and b["qualification_reference"]=="NONE_MOCK_ONLY" and b["unit_scale"]=={"PAPER":2,"COUPON":3,"STAMP":4},"FEEDBACK_SCOPE")
    f,e,post,bal=b["source_facts"],b["events"],b["postings"],b["balances"]
    need(len(f)==ex["facts"] and len(e)==ex["events"] and len(post)==ex["postings"],"FEEDBACK_COUNTS")
    need([[x["source_id"],x["linked_event"]] for x in f]==LINKS[kind][:n],"SOURCE_LINKS")
    need([x["receipt"]["status"] for x in f]==STATUS[kind][:n],"SOURCE_DISPOSITION")
    ev={x["event_id"]:x for x in e};need(len(ev)==len(e),"EVENT_DUPLICATE")
    for i,x in enumerate(f,1):
        q=x["payload"];r=x["receipt"];link=x["linked_event"]
        need(x["seq"]==i and q["id"]==x["source_id"] and hashobj(q)==x["payload_sha256"] and r["event_id"]==x["source_id"] and r["scope"]==p["scope"] and zero_int(r["real_orders"]) and r["real_funds"] is False and zero_int(r["external_dispatches"]) and q["target_event"]==link,"SOURCE_HASH_SCOPE")
        need((link is None and q["target_sha256"] is None) or (link in ev and q["target_sha256"]==ev[link]["payload_sha256"]),"EVENT_BINDING")
    need(len([x for x in f if x["linked_event"] is not None])==len(e),"ORPHAN_EFFECT")
    for i,x in enumerate(e,1):
        r=x["receipt"];need(x["seq"]==i and hashobj(x["payload"])==x["payload_sha256"] and x["payload"]["id"]==x["event_id"] and r["event_id"]==x["event_id"] and r["scope"]==p["scope"] and zero_int(r["real_orders"]) and r["real_funds"] is False and zero_int(r["external_dispatches"]),"ECONOMIC_EVENT_SCOPE")
    # Independently verify the exact existing literal postings, not a write ledger.
    literal=[["L01",0,"origin","PAPER",-1000],["L01",1,"wallet","PAPER",1000],["L01",2,"origin","COUPON",-6],["L01",3,"storage","COUPON",6],
             ["L02",0,"storage","COUPON",-2],["L02",1,"wallet","COUPON",2],["L02",2,"wallet","PAPER",-51],["L02",3,"storage","PAPER",50],["L02",4,"fee-sink","PAPER",1]]
    if kind=="pool":literal.extend([["L03",0,"storage","COUPON",-1],["L03",1,"wallet","COUPON",1],["L03",2,"wallet","PAPER",-26],["L03",3,"storage","PAPER",25],["L03",4,"fee-sink","PAPER",1],["L04",0,"wallet","PAPER",-2],["L04",1,"fee-sink","PAPER",2]])
    need(post==literal[:ex["postings"]],"LITERAL_POSTINGS")
    sums={};unit_total={u:0 for u in b["unit_scale"]};ords={}
    for eid,i,acct,u,v in post:
        need(eid in ev and i==ords.get(eid,0) and acct in ("origin","wallet","storage","fee-sink") and u in unit_total and type(v) is int,"POSTING_SCOPE")
        ords[eid]=i+1;sums[acct,u]=sums.get((acct,u),0)+v;unit_total[u]+=v
    need(all(v==0 for v in unit_total.values()) and [[a,u,v] for (a,u),v in sorted(sums.items()) if v]!=[] and [[a,u,v] for (a,u),v in sorted(sums.items()) if v]==bal,"BALANCE_INDEPENDENT")
    need(sums.get(("wallet","PAPER"),0)==ex["cash"] and sums.get(("wallet","COUPON"),0)==ex["holding"] and sums.get(("fee-sink","PAPER"),0)==ex["fee"],"EXACT_ECONOMIC_TOTALS")
    s=b["summary"]
    need(s["scope"]==p["scope"] and s["source_facts"]==ex["facts"] and s["ledger_events"]==ex["events"] and s["posting_rows"]==ex["postings"] and s["cash"]==ex["cash"] and s["holding"]==ex["holding"] and zero_int(s["real_orders"]) and s["real_funds"] is False and zero_int(s["external_dispatches"]) and s["balanced_by_unit"]==unit_total,"RECONCILIATION_SCOPE")
    if kind=="pool":
        need(s["status"]==ex["state"] and s["external_unknown"] is True and s["current_version"]=="A:v2" and s["pool_reserve"]==ex["reserve"] and s["pool_available"]==ex["cash"]-ex["reserve"] and s["fee"]==ex["fee"] and s["new_risk_authorized"] is False,"POOL_STATE")
        need(s["responsibility"]=={"A:v1":{"holding":2,"remaining":1,"principal":50,"fee":1,"reserve":26},"A:v2":{"holding":0,"remaining":2,"principal":0,"fee":0,"reserve":52},"OWNER_EXTERNAL":{"holding":1,"remaining":0,"principal":25,"fee":1,"reserve":0},"UNKNOWN_ATTRIBUTION":{"holding":0,"remaining":0,"principal":0,"fee":2,"reserve":0}},"POOL_RESPONSIBILITY")
        need(f[7]["payload"]["q"] is None and f[7]["payload"]["fee"] is None and f[7]["linked_event"] is None and f[8]["payload"]["strategy_version"] is None,"UNKNOWN_NO_INVENTED_FACT")
    else:
        need(s["phase"]==ex["state"] and s["unknown"] is ex["unknown"] and s["reserve"]==ex["reserve"] and s["remaining"]==ex["remaining"] and s["available"]==ex["cash"]-ex["reserve"] and s["fees"]==ex["fee"] and s["historical_unknown_facts"]==2,"UNKNOWN_STATE")
    return {"research_evidence_id":evidence_key(b),"partition":kind,"snapshot":label,"source_facts":len(f),"confirmed_artificial_ledger_events":len(e),"exact_postings":len(post),"known_artificial_fee_paper_ticks":ex["fee"],"known_artificial_remaining_coupon_ticks":ex["remaining"],"known_artificial_reserve_paper_ticks":ex["reserve"],"unresolved":ex["unknown"],"risk_authorized":False,"source_fact_time":"UNKNOWN","scientific_inference":"NOT_EVALUATED","actual_cost_comparison":None}
def consume(root,filename,file_pin,source_pin):
    rootcheck(root);need(filename in {x+".json" for x in SNAPS}|{x+"-restored.json" for x in SNAPS}|{"conflict.json","bad-scope.json"},"FIXED_FEEDBACK_FILE")
    f=root/"feedback"/filename
    need(f.is_file() and not f.is_symlink() and f.stat().st_size<=131072,"FEEDBACK_FILE_SCOPE")
    raw=f.read_bytes();need(len(raw)<=131072 and validpin(file_pin) and sha(raw)==file_pin,"FEEDBACK_FILE_PIN")
    v=json.loads(raw);need(enc(v)==raw and set(v)=={"evidence","evidence_sha256","observer_read_at","observer_state","source_fact_time"} and v["observer_state"]=="CLOSED_LOCAL_READ_COMPLETED" and v["source_fact_time"]=="UNKNOWN","FEEDBACK_ENVELOPE")
    when=dt.datetime.fromisoformat(v["observer_read_at"]);need(when.utcoffset()==dt.timedelta(0),"OBSERVER_CLOCK")
    b=v["evidence"];need(hashobj(b)==v["evidence_sha256"] and validpin(source_pin) and b["source_db_sha256"]==source_pin,"FEEDBACK_IDENTITY")
    need(canonical(b["scope"])==canonical(SCOPES),"FEEDBACK_SCOPE")
    key=evidence_key(b);p=root/"research-receipts"/(key+".json")
    if p.exists():
        existing=json.loads(p.read_bytes())
        need(existing["evidence_sha256"]==v["evidence_sha256"] and existing["source_db_sha256"]==source_pin,"FEEDBACK_IDENTITY_CONFLICT")
    derived=validate_body(b)
    receipt={"schema":"DF-FR.C5.R1.RESEARCH_ONLY_RECEIPT.v1","run_id":RUN,"evidence_sha256":v["evidence_sha256"],"source_db_sha256":source_pin,"research_only":True,"qualification":"NOT_EVALUATED","esa_granted":False,"registry_admission":False,"task_admission":False,"real_execution_authorized":False,"real_orders":0,"derived":derived}
    out=enc(receipt)
    if p.exists():
        need(p.read_bytes()==out and not p.is_symlink(),"RECEIPT_CONFLICT");status="REPLAY_NO_NEW_RESEARCH_RECEIPT"
    else:
        # Immutable receipt, not a market ledger or new task/state engine. Publish without overwrite.
        tmp=root/"research-receipts"/(key+".tmp")
        write_new(tmp,out)
        os.link(tmp,p);tmp.unlink()
        fd=os.open(p.parent,os.O_RDONLY|getattr(os,"O_DIRECTORY",0));os.fsync(fd);os.close(fd)
        need(p.read_bytes()==out,"RECEIPT_READBACK");status="RESEARCH_ONLY_CONSUMED"
    return {"status":status,"key":key,"receipt_sha256":sha(out),"evidence_sha256":v["evidence_sha256"],"real_orders":0,"esa_granted":False,"task_admission":False,"registry_admission":False}
def copy_closed(src,dest):
    pin=snap(src);b=src.read_bytes();need(sha(b)==pin,"COPY_SOURCE_CHANGED");write_new(dest,b);need(snap(dest)==pin==snap(src),"COPY_READBACK");return pin
def run(root):
    os.umask(0o077);root.mkdir(mode=0o700,exist_ok=False);rootcheck(root);fixed_source(root)
    for n in ("feedback","research-receipts","recovery"):(root/n).mkdir(mode=0o700)
    calls=[];checks=[];t=time.monotonic()
    env={k:v for k,v in os.environ.items() if k not in ("PYTHONPATH","PYTHONHOME")};env["PYTHONDONTWRITEBYTECODE"]="1"
    def check(k,v):need(v,k);checks.append(k)
    def cmd(label,argv,cwd,expected=0):
        start=utc()
        try:r=subprocess.run(argv,cwd=cwd,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30)
        except subprocess.TimeoutExpired as e:
            write_new(root/(f"call-{len(calls):03}.stdout"),e.stdout or b"")
            write_new(root/(f"call-{len(calls):03}.stderr"),e.stderr or b"")
            write_new(root/(f"call-{len(calls):03}.json"),enc({"label":label,"status":"TIMEOUT_HOLD","started_utc":start,"finished_utc":utc()}))
            raise ValueError("CALL_TIMEOUT_HOLD") from None
        end=utc()
        write_new(root/(f"call-{len(calls):03}.stdout"),r.stdout);write_new(root/(f"call-{len(calls):03}.stderr"),r.stderr)
        try:v=json.loads(r.stdout) if r.stdout else None
        except (ValueError,UnicodeError):v=None
        record={"label":label,"exit":r.returncode,"stdout_sha256":sha(r.stdout),"stdout_bytes":len(r.stdout),"stderr_sha256":sha(r.stderr),"stderr_bytes":len(r.stderr),"started_utc":start,"finished_utc":end,"result":v}
        # Durable local process-by-process evidence even upon unexpected failure.
        write_new(root/(f"call-{len(calls):03}.json"),enc(record));calls.append(record)
        check(label+"_exit",r.returncode==expected and not r.stderr and (v is None if expected==71 else isinstance(v,dict)))
        return v
    def fixture(kind,*argv,exit=0):
        return cmd(kind+"_"+"_".join(str(x) for x in argv if not isinstance(x,Path)),[sys.executable,"-B","-m","df_fr_c."+PROFILES[kind]["module"],*map(str,argv)],root/"source"/kind,exit)
    def control_cmd(label,action,*args,exit=0):
        return cmd(label,[sys.executable,"-I","-B",str(Path(__file__).resolve()),action,"--root",str(root),*map(str,args)],root,exit)
    pool=root/"pool.sqlite";unk=root/"unknown.sqlite"
    fixture("pool","init",pool)
    for n in ("opening","v1-reserve","v1-partial","activate-v2","v2-reserve","owner-confirmed","global-risk-probe","external-unknown","unknown-fee"):fixture("pool","step",pool,n)
    p0=snap(pool);q=fixture("pool","reconcile",pool);check("pool_closed_oracle",q["status"]=="HOLD_EXTERNAL_UNKNOWN" and (q["cash"],q["holding"],q["pool_reserve"],q["fee"])==(921,3,78,4) and snap(pool)==p0)
    q=fixture("pool","step",pool,"unknown-fee");check("pool_replay_no_effect",q["status"]=="REPLAY_NO_NEW_EFFECT" and snap(pool)==p0)
    fixture("pool","step",pool,"conflict-owner",exit=2);check("pool_conflict_no_effect",snap(pool)==p0)
    fixture("unknown","init",unk)
    for n in ("opening","unknown-intent","unknown-cancel","risk-before"):fixture("unknown","step",unk,n)
    waiting=copy_closed(unk,root/"unknown-waiting.sqlite")
    q=fixture("unknown","reconcile",unk);check("waiting_unchanged",q["phase"]=="UNKNOWN_CANCEL" and (q["cash"],q["holding"],q["reserve"],q["ledger_events"])==(1000,0,78,1) and snap(unk)==waiting)
    fixture("unknown","step",unk,"late-partial","--fault","postcommit",exit=71)
    after=snap(unk);q=fixture("unknown","reconcile",unk);check("postcommit_reopen_exact",q["phase"]=="PARTIAL_UNKNOWN_REMAINDER" and (q["cash"],q["holding"],q["remaining"],q["reserve"],q["fees"],q["ledger_events"])==(949,2,1,26,1,2) and snap(unk)==after)
    copy_closed(unk,root/"unknown-postcommit.sqlite")
    q=fixture("unknown","step",unk,"late-partial");check("late_partial_replay_no_effect",q["status"]=="REPLAY_NO_NEW_EFFECT" and snap(unk)==after)
    fixture("unknown","step",unk,"conflict-partial",exit=2);check("late_conflict_no_effect",snap(unk)==after)
    q=fixture("unknown","step",unk,"risk-after");check("unknown_risk_still_refused",q["status"]=="REFUSED_NEW_RISK_UNKNOWN")
    q=fixture("unknown","step",unk,"confirmed-cancel");check("explicit_cancel_no_effect",q["status"]=="CONFIRMED_CANCEL_NO_EFFECT")
    u0=snap(unk);q=fixture("unknown","reconcile",unk);check("unknown_confirmed_terminal",q["phase"]=="CONFIRMED_CANCELLED_REMAINDER" and (q["cash"],q["holding"],q["remaining"],q["reserve"],q["fees"],q["ledger_events"])==(949,2,0,0,1,2) and q["unknown"] is False and snap(unk)==u0)
    # Four closed source snapshots; independent exact recovery copies are observation-only.
    pins={l:snap(source_path(root,l)) for l in SNAPS};feedback_pins={};receipt_pins={}
    for label,pin in pins.items():
        copy_closed(source_path(root,label),source_path(root,label,True))
        first=control_cmd("project_"+label,"project","--snapshot",label,"--source-pin",pin)
        f=root/"feedback"/(label+".json");write_new(f,enc(first));fp=sha(f.read_bytes());feedback_pins[f.name]=fp
        a=control_cmd("consume_"+label,"consume","--filename",f.name,"--file-pin",fp,"--source-pin",pin);check("new_receipt_"+label,a["status"]=="RESEARCH_ONLY_CONSUMED")
        restored=control_cmd("recover_read_"+label,"project","--snapshot",label,"--source-pin",pin,"--restored");check("restored_evidence_"+label,restored["evidence"]==first["evidence"] and restored["evidence_sha256"]==first["evidence_sha256"])
        g=root/"feedback"/(label+"-restored.json");write_new(g,enc(restored));gp=sha(g.read_bytes());feedback_pins[g.name]=gp
        a2=control_cmd("consume_replay_"+label,"consume","--filename",g.name,"--file-pin",gp,"--source-pin",pin);check("same_receipt_"+label,a2["status"]=="REPLAY_NO_NEW_RESEARCH_RECEIPT" and a2["receipt_sha256"]==a["receipt_sha256"] and a2["key"]==a["key"])
        receipt_pins[a["key"]+".json"]=a["receipt_sha256"]
    label="pool-final";f=root/"feedback"/(label+".json");fp=feedback_pins[f.name];pin=pins[label]
    control_cmd("reject_wrong_source","consume","--filename",f.name,"--file-pin",fp,"--source-pin","0"*64,exit=2)
    control_cmd("reject_wrong_feedback_pin","consume","--filename",f.name,"--file-pin","0"*64,"--source-pin",pin,exit=2)
    control_cmd("reject_wrong_db_pin","project","--snapshot",label,"--source-pin","0"*64,exit=2)
    bad=json.loads(f.read_bytes());bad["evidence"]["summary"]["fee"]+=1;bad["evidence_sha256"]=hashobj(bad["evidence"])
    g=root/"feedback"/"conflict.json";write_new(g,enc(bad));r=control_cmd("reject_conflicting_body","consume","--filename",g.name,"--file-pin",sha(g.read_bytes()),"--source-pin",pin,exit=2);check("explicit_conflict",r["reason"]=="FEEDBACK_IDENTITY_CONFLICT")
    # Wrong real-scope claim is refused before examining any receipt.
    bad=json.loads(f.read_bytes());bad["evidence"]["scope"]["real_execution_authorized"]=True;bad["evidence_sha256"]=hashobj(bad["evidence"])
    g=root/"feedback"/"bad-scope.json";write_new(g,enc(bad));r=control_cmd("reject_real_scope_claim","consume","--filename",g.name,"--file-pin",sha(g.read_bytes()),"--source-pin",pin,exit=2);check("explicit_scope_refusal",r["reason"]=="FEEDBACK_SCOPE")
    check("exact_consumer_receipt_set",{p.name:sha(p.read_bytes()) for p in (root/"research-receipts").iterdir()}==receipt_pins)
    check("all_sources_and_recovery_copies_unchanged",all(snap(source_path(root,l))==pin==snap(source_path(root,l,True)) for l,pin in pins.items()))
    for kind in PROFILES:fixture_pins(root,kind)
    actual={"status":"PASS_SCOPED_C5_R1_MOCK_ONLY","run_id":RUN,"calls":calls,"check_count":len(checks),"checks":checks,"source_db_sha256":pins,"research_receipt_sha256":receipt_pins,"feedback_sha256":feedback_pins,"separate_partitions":True,"combined_account":False,"actual_execution_feedback":"NOT_RUN","real_orders":0,"real_funds":False,"external_dispatches":0,"esa_granted":False,"new_fees":False,"elapsed_s":time.monotonic()-t}
    write_new(root/"actual.json",enc(actual));return actual
def main():
    a=argparse.ArgumentParser();a.add_argument("action",choices=("run","project","consume"));a.add_argument("--root",type=Path,required=True);a.add_argument("--snapshot",choices=tuple(SNAPS));a.add_argument("--source-pin");a.add_argument("--restored",action="store_true");a.add_argument("--filename");a.add_argument("--file-pin");x=a.parse_args()
    root=x.root.absolute()
    try:
        if x.action=="run":
            need(not any((x.snapshot,x.source_pin,x.restored,x.filename,x.file_pin)),"OPTIONS");v=run(root)
        elif x.action=="project":
            need(x.snapshot and x.source_pin and not (x.filename or x.file_pin),"OPTIONS");v=read_closed(root,x.snapshot,x.source_pin,x.restored)
        else:
            need(x.filename and x.file_pin and x.source_pin and not (x.snapshot or x.restored),"OPTIONS");v=consume(root,x.filename,x.file_pin,x.source_pin)
        sys.stdout.buffer.write(enc(v));return 0
    except (ValueError,OSError,TypeError,KeyError,sqlite3.Error,subprocess.SubprocessError,ImportError) as e:
        reason=str(e);reason=reason if re.fullmatch("[A-Z0-9_]{1,100}",reason) else "LOCAL_CONTRACT_HOLD"
        sys.stdout.buffer.write(enc({"status":"HOLD_NO_MORE_ACTION","reason":reason,"real_orders":0}));return 2
if __name__=="__main__":raise SystemExit(main())
