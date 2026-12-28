#!/usr/bin/env python3
"""N-PORT fund-flow association, one fixed archived cohort. Private source/ledger only."""
import argparse, csv, datetime as dt, hashlib, io, json, math, os, re, stat, time, zipfile
from collections import Counter, defaultdict
from decimal import Decimal as D, InvalidOperation, getcontext
from pathlib import Path
getcontext().prec=40
HEADERS=json.loads(r'''{"EXPLANATORY_NOTE.tsv":["ACCESSION_NUMBER","EXPLANATORY_NOTE_ID","ITEM_NO","EXPLANATORY_NOTE"],"FUND_REPORTED_HOLDING.tsv":["ACCESSION_NUMBER","HOLDING_ID","ISSUER_NAME","ISSUER_LEI","ISSUER_TITLE","ISSUER_CUSIP","BALANCE","UNIT","OTHER_UNIT_DESC","CURRENCY_CODE","CURRENCY_VALUE","EXCHANGE_RATE","PERCENTAGE","PAYOFF_PROFILE","ASSET_CAT","OTHER_ASSET","ISSUER_TYPE","OTHER_ISSUER","INVESTMENT_COUNTRY","IS_RESTRICTED_SECURITY","FAIR_VALUE_LEVEL","DERIVATIVE_CAT"],"FUND_REPORTED_INFO.tsv":["ACCESSION_NUMBER","SERIES_NAME","SERIES_ID","SERIES_LEI","TOTAL_ASSETS","TOTAL_LIABILITIES","NET_ASSETS","ASSETS_ATTRBT_TO_MISC_SECURITY","ASSETS_INVESTED","BORROWING_PAY_WITHIN_1YR","CTRLD_COMPANIES_PAY_WITHIN_1YR","OTHER_AFFILIA_PAY_WITHIN_1YR","OTHER_PAY_WITHIN_1YR","BORROWING_PAY_AFTER_1YR","CTRLD_COMPANIES_PAY_AFTER_1YR","OTHER_AFFILIA_PAY_AFTER_1YR","OTHER_PAY_AFTER_1YR","DELAYED_DELIVERY","STANDBY_COMMITMENT","LIQUIDATION_PREFERENCE","CASH_NOT_RPTD_IN_C_OR_D","CREDIT_SPREAD_3MON_INVEST","CREDIT_SPREAD_1YR_INVEST","CREDIT_SPREAD_5YR_INVEST","CREDIT_SPREAD_10YR_INVEST","CREDIT_SPREAD_30YR_INVEST","CREDIT_SPREAD_3MON_NONINVEST","CREDIT_SPREAD_1YR_NONINVEST","CREDIT_SPREAD_5YR_NONINVEST","CREDIT_SPREAD_10YR_NONINVEST","CREDIT_SPREAD_30YR_NONINVEST","IS_NON_CASH_COLLATERAL","NET_REALIZE_GAIN_NONDERIV_MON1","NET_UNREALIZE_AP_NONDERIV_MON1","NET_REALIZE_GAIN_NONDERIV_MON2","NET_UNREALIZE_AP_NONDERIV_MON2","NET_REALIZE_GAIN_NONDERIV_MON3","NET_UNREALIZE_AP_NONDERIV_MON3","SALES_FLOW_MON1","REINVESTMENT_FLOW_MON1","REDEMPTION_FLOW_MON1","SALES_FLOW_MON2","REINVESTMENT_FLOW_MON2","REDEMPTION_FLOW_MON2","SALES_FLOW_MON3","REINVESTMENT_FLOW_MON3","REDEMPTION_FLOW_MON3"],"MONTHLY_TOTAL_RETURN.tsv":["ACCESSION_NUMBER","MONTHLY_TOTAL_RETURN_ID","CLASS_ID","MONTHLY_TOTAL_RETURN1","MONTHLY_TOTAL_RETURN2","MONTHLY_TOTAL_RETURN3"],"REGISTRANT.tsv":["ACCESSION_NUMBER","CIK","REGISTRANT_NAME","FILE_NUM","LEI","ADDRESS1","ADDRESS2","CITY","STATE","COUNTRY","ZIP","PHONE"],"SUBMISSION.tsv":["ACCESSION_NUMBER","FILING_DATE","FILE_NUM","SUB_TYPE","REPORT_ENDING_PERIOD","REPORT_DATE","IS_LAST_FILING"]}''')
Q1_SHA="b88674c295ca8b1f25d7396d6e779dc66428bc8ba8d7d435b28e05efb9e1f0b8"
Q1_BYTES=342516796
Q3_SHA="57900ea865f16f5fc717b0185ba7a73a0d0fb84a00441f9ccebdde0437c937a1"
Q3_BYTES=380417219
ACCN=re.compile(r"[0-9]{10}-[0-9]{2}-[0-9]{6}\Z")
SER=re.compile(r"S[0-9]{9}\Z")
CLS=re.compile(r"C[0-9]{9}\Z")
MONTHS={v:i for i,v in enumerate("JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split(),1)}
MIN_COHORT=100
MIN_COMPLETE=3
MIN_COVER=D("0.80")
MATERIAL=D("0.005")
def req(v,tag):
    if not v: raise ValueError(tag)
def decimal(s):
    if not isinstance(s,str) or not s.strip(): raise ValueError("MISSING_NUMERIC")
    try: x=D(s)
    except InvalidOperation: raise ValueError("BAD_NUMERIC") from None
    if not x.is_finite(): raise ValueError("BAD_NUMERIC")
    return x
def date(s):
    m=re.fullmatch(r"([0-9]{2})-([A-Za-z]{3})-([0-9]{4})",s or "")
    if not m or m[2].upper() not in MONTHS: raise ValueError("BAD_DATE")
    return dt.date(int(m[3]),MONTHS[m[2].upper()],int(m[1]))
def sha_file(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
    return h.hexdigest()
def raw_pin(p,n,sha):
    req(p.is_file() and not p.is_symlink() and p.stat().st_size==n,"SOURCE_SIZE")
    req(sha_file(p)==sha,"SOURCE_SHA")
    return {"bytes":n,"sha256":sha}
def canon(x):
    return (json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)+"\n").encode()
def write_new(path,data):
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"wb") as f: f.write(data); f.flush(); os.fsync(f.fileno())
    req(path.read_bytes()==data,"PRIVATE_READBACK")
    return {"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()}
def outnum(x): return None if x is None else float(x)
def rows(z,name,c):
    req(len([i for i in z.infolist() if i.filename==name])==1,"MEMBER_IDENTITY")
    inf=z.getinfo(name)
    req(inf.file_size<=1_300_000_000,"MEMBER_SIZE")
    with z.open(inf) as raw, io.TextIOWrapper(raw,encoding="utf-8-sig",newline="") as f:
        it=csv.reader(f,delimiter="\t",strict=True)
        hdr=next(it); req(hdr==HEADERS[name],"HEADER_MISMATCH_"+name)
        for row in it:
            req(len(row)==len(hdr),"ROW_SHAPE_"+name)
            c[name]+=1
            yield dict(zip(hdr,row))
def orig_index(z,when,start,end,c):
    # read only matching report date and dates. Keep amendment presence, not amendment values.
    subs={}
    for r in rows(z,"SUBMISSION.tsv",c):
        if not r["REPORT_DATE"]: c["blank_report_date"]+=1; continue
        rd=date(r["REPORT_DATE"])
        if rd!=when: continue
        if not r["FILING_DATE"]: c["matching_blank_filing_date"]+=1; continue
        fd=date(r["FILING_DATE"])
        if not start<=fd<=end: c["matching_outside_filing_window"]+=1; continue
        a=r["ACCESSION_NUMBER"]
        req(bool(ACCN.fullmatch(a)) and a not in subs,"SUBMISSION_KEY")
        typ=r["SUB_TYPE"]
        if typ not in ("NPORT-P","NPORT-P/A","NT NPORT-P"):
            c["matching_other_sub_type"]+=1; continue
        subs[a]=(typ,r["IS_LAST_FILING"],fd)
        c["matching_"+typ]+=1
    reg={}; funds={}
    for r in rows(z,"REGISTRANT.tsv",c):
        a=r["ACCESSION_NUMBER"]
        if a not in subs: continue
        req(a not in reg,"REGISTRANT_PK")
        reg[a]=r["CIK"]
    for r in rows(z,"FUND_REPORTED_INFO.tsv",c):
        a=r["ACCESSION_NUMBER"]
        if a not in subs: continue
        req(a not in funds,"FUND_PK")
        # Do not parse target economic fund info or amendment values.
        funds[a]=r if when.year==2020 and subs[a][0]=="NPORT-P" else {"SERIES_ID":r["SERIES_ID"]}
    keys=defaultdict(list)
    for a,(typ,last,fd) in subs.items():
        cik=reg.get(a,""); sid=funds.get(a,{}).get("SERIES_ID","")
        if not (re.fullmatch(r"[0-9]{1,10}",cik) and int(cik)>0 and SER.fullmatch(sid)):
            c["identity_missing_"+typ]+=1; continue
        keys[(str(int(cik)),sid)].append((a,typ,last,fd))
    return keys,funds
def returns(z,acc,c):
    d=defaultdict(lambda:defaultdict(list)); pks=defaultdict(set); bad=set()
    for r in rows(z,"MONTHLY_TOTAL_RETURN.tsv",c):
        a=r["ACCESSION_NUMBER"]
        if a not in acc: continue
        k=r["MONTHLY_TOTAL_RETURN_ID"]
        if not re.fullmatch(r"[0-9]+",k or "") or k in pks[a]: bad.add(a)
        pks[a].add(k)
        cl=r["CLASS_ID"]
        if not CLS.fullmatch(cl or ""): c["return_nonclass_row"]+=1; continue
        d[a][cl].append(tuple(r["MONTHLY_TOTAL_RETURN"+str(i)] for i in (1,2,3)))
    return d,bad
def compound(v):
    req(len(v)==3,"RETURN_LENGTH")
    x=[decimal(s) for s in v]
    req(all(t>=-100 for t in x),"RETURN_BELOW_MINUS_100")
    return (1+x[0]/100)*(1+x[1]/100)*(1+x[2]/100)-1
def share_class(rmap,bad,a,chosen=None):
    if a in bad: return "RETURN_PK_INVALID",None,None
    classes=rmap.get(a,{})
    if not classes: return "NO_CLASS",None,None
    cl=min(classes) if chosen is None else chosen
    val=classes.get(cl)
    if val is None: return "LOCKED_CLASS_ABSENT",cl,None
    if len(val)!=1: return "CLASS_AMBIGUOUS",cl,None
    if any(x.strip().upper() in ("","N/A","NA") for x in val[0]):
        return "CLASS_RETURN_MISSING_OR_NA",cl,None
    try: return "OK",cl,compound(val[0])
    except ValueError: return "CLASS_RETURN_INVALID",cl,None
def holdings(z,acc,c):
    # Stream only initial archive; memory bounded by candidate-only sets, never store securities or values.
    agg=defaultdict(lambda: {"n":0,"p":D(0),"unknown":0,"bad":False})
    seen=defaultdict(set)
    for r in rows(z,"FUND_REPORTED_HOLDING.tsv",c):
        a=r["ACCESSION_NUMBER"]
        if a not in acc: continue
        t=agg[a]; t["n"]+=1
        k=r["HOLDING_ID"]
        if not re.fullmatch(r"[0-9]+",k or "") or k in seen[a]: t["bad"]=True
        seen[a].add(k)
        try: p=decimal(r["PERCENTAGE"])
        except ValueError: t["unknown"]+=1; continue
        asset=r["ASSET_CAT"]; issuer=r["ISSUER_TYPE"]; country=r["INVESTMENT_COUNTRY"]
        profile=r["PAYOFF_PROFILE"]
        if not asset or profile not in ("Long","Short","N/A"):
            t["unknown"]+=1; continue
        if asset=="EC" and (not issuer or not re.fullmatch(r"[A-Z]{2}",country or "")):
            t["unknown"]+=1; continue
        if (asset,issuer,country,profile)==("EC","CORP","US","Long"):
            if p<0: t["bad"]=True
            else: t["p"]+=p
    return agg
def flow(f):
    nav=decimal(f["NET_ASSETS"]); req(nav>0,"NAV_NONPOSITIVE")
    sales=[decimal(f["SALES_FLOW_MON"+str(i)]) for i in (1,2,3)]
    red=[decimal(f["REDEMPTION_FLOW_MON"+str(i)]) for i in (1,2,3)]
    req(all(x>=0 for x in sales+red),"NEGATIVE_FLOW_COMPONENT")
    return nav,(sum(sales)-sum(red))/nav
def original(items):
    return [i for i in items if i[1]=="NPORT-P"]
def first_panel(z,c):
    keys,funds=orig_index(z,dt.date(2020,12,31),dt.date(2021,1,1),dt.date(2021,2,28),c)
    pool={}
    for key,items in sorted(keys.items()):
        xs=original(items); c["feature_keys_total"]+=1
        if len(xs)!=1: c["feature_HOLD_original_count_"+str(len(xs))]+=1; continue
        a,_,last,fd=xs[0]
        if last!="N": c["feature_HOLD_terminal_or_unknown"]+=1; continue
        pool[a]=(key,fd,len(items)-1)
    rmap,bad=returns(z,pool,c); hh=holdings(z,pool,c)
    selected=[]
    for a,(key,fd,other) in sorted(pool.items()):
        t=hh.get(a)
        if not t or t["bad"] or t["unknown"]:
            c["feature_HOLD_holding_unknown_or_invalid"]+=1; continue
        if not D(80)<=t["p"]<=D(120):
            c["feature_OUTSIDE_equity_domain"]+=1; continue
        status,cl,prior=share_class(rmap,bad,a)
        if status!="OK": c["feature_HOLD_"+status]+=1; continue
        try: nav,fl=flow(funds[a])
        except ValueError: c["feature_HOLD_flow_or_nav"]+=1; continue
        selected.append({"key":key,"acc":a,"class":cl,"filing":fd.isoformat(),"other":other,
                         "equity":t["p"],"nav":nav,"flow":fl,"prior":prior})
    c["feature_cohort"]=len(selected)
    c["feature_cohort_other_filing_present"]=sum(r["other"]>0 for r in selected)
    return selected
def cut(v,num,den):
    req(v and 0<num<den,"QUANTILE_INPUT")
    x=sorted(v); return x[(len(x)*num+den-1)//den-1]
def bin3(x,cuts): return int(x>cuts[0])+int(x>cuts[1])
def assign(cohort):
    if not cohort: return [],{}
    n=[r["nav"] for r in cohort]; p=[r["prior"] for r in cohort]
    ns=(cut(n,1,3),cut(n,2,3)); ps=(cut(p,1,3),cut(p,2,3))
    blocks=defaultdict(list)
    for r in cohort:
        r["block"]=[bin3(r["nav"],ns),bin3(r["prior"],ps)]
        blocks[tuple(r["block"])].append(r)
    thresholds={"size":ns,"prior":ps}
    for b,rs in sorted(blocks.items()):
        lo=cut([r["flow"] for r in rs],1,4); hi=cut([r["flow"] for r in rs],3,4)
        thresholds["block_"+str(b)]=(lo,hi)
        for r in rs: r["group"]="LOW" if r["flow"]<lo else "HIGH" if r["flow"]>hi else "MIDDLE_TIES"
    return cohort,thresholds
def encode_row(r):
    return {k:(str(v) if isinstance(v,D) else v) for k,v in r.items()}
def target_panel(z,cohort,c):
    keys,_=orig_index(z,dt.date(2021,6,30),dt.date(2021,7,1),dt.date(2021,9,30),c)
    used={}
    for r in cohort:
        xs=keys.get(tuple(r["key"]),[])
        originals=original(xs)
        r["target_other_filing_count"]=len(xs)-len(originals)
        r["target_amendment_count"]=sum(i[1]=="NPORT-P/A" for i in xs)
        r["target_termination_observed"]=any(i[2]=="Y" for i in xs)
        r["target"]=None; r["target_status"]="NO_ORIGINAL_TARGET" if not originals else "AMBIGUOUS_ORIGINAL_TARGET"
        if len(originals)!=1: continue
        a,_,last,fd=originals[0]
        r["target_acc"]=a; r["target_filing"]=fd.isoformat(); r["target_last"]=last
        used[a]=r
    ret,bad=returns(z,used,c)
    for a,r in used.items():
        status,_,value=share_class(ret,bad,a,r["class"])
        r["target_status"]=status; r["target"]=value
    return cohort
def mean(v): return sum(v)/len(v) if v else None
def group_summary(rows):
    vals=[r["target"] for r in rows if r.get("target") is not None]
    return {"initial":len(rows),"complete":len(vals),"missing":len(rows)-len(vals),
            "coverage":outnum(D(len(vals))/len(rows)) if rows else None,
            "mean_target_decimal_return":outnum(mean(vals)),
            "negative_complete":sum(x<0 for x in vals),
            "target_status":dict(sorted(Counter(r["target_status"] for r in rows).items())),
            "target_amendment_present":sum(r["target_amendment_count"]>0 for r in rows),
            "target_termination_observed":sum(r["target_termination_observed"] for r in rows)}
def summarize(panel):
    groups={g:group_summary([r for r in panel if r["group"]==g]) for g in ("HIGH","LOW","MIDDLE_TIES")}
    blocks=[]; contributions=[]; good=len(panel)>=MIN_COHORT
    for i in range(3):
        for j in range(3):
            rs=[r for r in panel if r["block"]==[i,j]]
            hv=[r for r in rs if r["group"]=="HIGH"]; lv=[r for r in rs if r["group"]=="LOW"]
            h=group_summary(hv); l=group_summary(lv)
            v1=[r["target"] for r in hv if r["target"] is not None]
            v2=[r["target"] for r in lv if r["target"] is not None]
            effect=mean(v1)-mean(v2) if v1 and v2 else None
            weight=D(len(rs))/len(panel) if panel else D(0)
            admissible=(len(v1)>=MIN_COMPLETE and len(v2)>=MIN_COMPLETE and D(len(v1))/len(hv)>=MIN_COVER and D(len(v2))/len(lv)>=MIN_COVER) if hv and lv else False
            good=good and admissible
            if effect is not None: contributions.append(weight*effect)
            blocks.append({"size_bin":i,"prior_bin":j,"initial":len(rs),"weight":outnum(weight),"high":h,"low":l,
                           "difference":outnum(effect),"coverage_ok":admissible})
    high=[r["target"] for r in panel if r["group"]=="HIGH" and r["target"] is not None]
    low=[r["target"] for r in panel if r["group"]=="LOW" and r["target"] is not None]
    primary=sum(contributions) if good else None
    raw=mean(high)-mean(low) if high and low else None
    # Prior-return high minus low, descriptive comparator, no outcome-based selection.
    p1=[r["target"] for r in panel if r["block"][1]==2 and r["target"] is not None]
    p0=[r["target"] for r in panel if r["block"][1]==0 and r["target"] is not None]
    momentum=mean(p1)-mean(p0) if p1 and p0 else None
    status="HOLD_COVERAGE" if primary is None else ("SUPPORTED_DESCRIPTIVE_POSITIVE_MATERIAL" if primary>=MATERIAL else ("DESCRIPTIVE_NEGATIVE_MATERIAL" if primary<=-MATERIAL else "NOT_SUPPORTED_MATERIAL_DESCRIPTIVE"))
    return {"status":status,"cohort":len(panel),"groups":groups,"blocks":blocks,"all":group_summary(panel),
            "raw_high_minus_low":outnum(raw),"primary_fixed_weight_high_minus_low":outnum(primary),
            "prior_return_tercile_difference":outnum(momentum),"registrant_cik_count":len({r["key"][0] for r in panel}),
            "positive_material_threshold_decimal":outnum(MATERIAL)}
def control():
    assert date("31-DEC-2020")==dt.date(2020,12,31)
    assert compound(("10","-10","0"))==D("-.01") and compound(("-10","0","10"))==D("-.01")
    assert share_class({"a":{"C000000002":[("1","1","1")],"C000000001":[("2","","2")]}},set(),"a")[0]=="CLASS_RETURN_MISSING_OR_NA"
    assert share_class({"a":{"C000000002":[("1","1","1")]}},set(),"a","C000000001")[0]=="LOCKED_CLASS_ABSENT"
    assert cut([D(0),D(1),D(2),D(3)],1,4)==0
    assert bin3(D(2),(D(2),D(3)))==0
    f={"NET_ASSETS":"100",**{"SALES_FLOW_MON"+str(i):"10" for i in (1,2,3)},**{"REDEMPTION_FLOW_MON"+str(i):"3" for i in (1,2,3)},**{"REINVESTMENT_FLOW_MON"+str(i):"999" for i in (1,2,3)}}
    assert flow(f)==(D(100),D(".21"))
    assert summarize([])["status"]=="HOLD_COVERAGE"
    assert cut([D(i) for i in range(6)],1,3)==1 and cut([D(i) for i in range(6)],2,3)==3
    assert original([("a","NPORT-P/A","N",None),("b","NPORT-P","N",None)])==[("b","NPORT-P","N",None)]
    toy=[]
    for i in range(3):
        for j in range(3):
            for k in range(12):
                g="LOW" if k<3 else "HIGH" if k>=9 else "MIDDLE_TIES"
                toy.append({"block":[i,j],"group":g,"key":[str(i),"synthetic"],"target":D(".01") if g=="HIGH" else D(0),
                            "target_status":"OK","target_amendment_count":0,"target_termination_observed":False})
    r=summarize(toy); assert r["status"]=="SUPPORTED_DESCRIPTIVE_POSITIVE_MATERIAL" and abs(r["primary_fixed_weight_high_minus_low"]-.01)<1e-14
    toy[0]["target"]=None; toy[0]["target_status"]="CLASS_RETURN_MISSING_OR_NA"
    assert summarize(toy)["status"]=="HOLD_COVERAGE"
    print(json.dumps({"status":"PASS_OFFLINE_CONTROLS","checks":12}))
def run(q1,q3,d):
    req(d.is_dir() and not d.is_symlink() and stat.S_IMODE(d.stat().st_mode)==0o700 and not any(d.iterdir()),"FRESH_PRIVATE_DIR_0700")
    p1=raw_pin(q1,Q1_BYTES,Q1_SHA); p3=raw_pin(q3,Q3_BYTES,Q3_SHA)
    t=time.monotonic(); c1=Counter(); c3=Counter()
    with zipfile.ZipFile(q1) as z: cohort=first_panel(z,c1)
    cohort,thresholds=assign(cohort)
    locked={"cohort":[encode_row(r) for r in cohort],"thresholds":{k:[str(x) for x in v] for k,v in thresholds.items()}}
    lock=write_new(d/"initial-lock.json",canon(locked))
    # Target content parsed only after durable first-lock write and readback.
    with zipfile.ZipFile(q3) as z: panel=target_panel(z,cohort,c3)
    ledger=write_new(d/"target-ledger.json",canon([encode_row(r) for r in panel]))
    req(raw_pin(q1,Q1_BYTES,Q1_SHA)==p1 and raw_pin(q3,Q3_BYTES,Q3_SHA)==p3,"SOURCE_CHANGED")
    res=summarize(panel); res.update({"source_q1":p1,"source_q3":p3,"initial_lock":lock,"target_ledger":ledger,
                       "feature_counts":dict(sorted(c1.items())),"target_counts":dict(sorted(c3.items())),
                       "elapsed_seconds":round(time.monotonic()-t,3),"raw_rows_public":0,"real_orders":0})
    print(json.dumps(res,sort_keys=True,indent=2,allow_nan=False))
if __name__=="__main__":
    p=argparse.ArgumentParser(); p.add_argument("--control",action="store_true")
    p.add_argument("--execute",action="store_true"); p.add_argument("--q1",type=Path); p.add_argument("--q3",type=Path); p.add_argument("--private-dir",type=Path)
    a=p.parse_args()
    if a.control and not a.execute: control()
    elif a.execute and not a.control and a.q1 and a.q3 and a.private_dir:
        try: run(a.q1,a.q3,a.private_dir)
        except (ValueError, OSError, zipfile.BadZipFile, csv.Error, InvalidOperation, UnicodeError, StopIteration, KeyError, OverflowError) as e:
            # Never print source row, path, or exception details.
            print(json.dumps({"status":"HOLD_EXCEPTION","error_type":type(e).__name__}))
            raise SystemExit(2)
    else: p.error("Specify one mode.")
