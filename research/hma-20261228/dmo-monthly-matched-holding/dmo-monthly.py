"""Fixed DMO monthly contract-return mechanism, private local inputs only."""
import argparse,collections,datetime as dt,decimal as de,hashlib,importlib.util,json,math,pathlib,random,re,sys
sys.dont_write_bytecode=True
D=de.Decimal;de.getcontext().prec=36
COB=dt.date(2013,1,2);INIT_SETTLE=dt.date(2013,1,3)
START=dt.date(2013,1,1);END=dt.date(2017,1,31)
TOL=D("0.000001")
PINS={
 "contract":"4f01c92429fac670d4705f70bc369c0a133651556ba0a3904731c03bc5ffef27",
 "d1a":"b8c5e51912124758a82e98ad42e3fc9f0a5bea84cd6fdfed490d2e59ab3fad8a",
 "calendar":"0b3741609f37adf9d1bd2d2f322e7dc494f1594f937c2dda7283c539695f2e6a",
 "selected":"7a0f4e103d99ddc050816ee31d1e6368d518374ebbe161256154dfd85ce6366c",
 "2013":"39d74ea51de60e1279fe47c30470b2e39dd9152d5e2cc1d4e7aa192e72f0eb58",
 "2014":"a9e081b5c33decb22347f3d5c5f080bfe0fe85e793c9a967f94dcb7897994685",
 "2015":"1653e2566577bbfe5ad3ad1ec58536729f75be7daefc350d74f8a3c0671c2069",
 "2016":"6e00b4dd3be2b45440b82e42db286c3402ea7526dbd5a16d0bcdae51ef5a6127"}
HEADERS=["Gilt Name","ISIN Code","Redemption Date","Close of Business Date","Clean Price (£)","Dirty Price (£)","Accrued Interest (£)","Yield (%)","Modified Duration"]
ARMS=("HIGH","LOW","EQUAL","RANDOM");COSTS=(0,5,10,25)
PAIR_SEED=20261228;BOOT_SEED=28062016;B=2000;BLOCK=6
class Hold(Exception):pass
def req(test,reason):
    if not test:raise Hold(reason)
def pin(path,key):
    b=pathlib.Path(path).read_bytes();req(hashlib.sha256(b).hexdigest()==PINS[key],"source_pin_"+key);return b
def calendar_ok(d):
    if not START<=d<=END:raise Hold("calendar_outside_scope")
def business(d,hol):
    calendar_ok(d);return d.weekday()<5 and d not in hol
def shift(d,n,hol):
    step=1 if n>=0 else -1
    while n:
        d+=dt.timedelta(days=step)
        if business(d,hol):n-=step
    calendar_ok(d);return d
def roll(d,hol):
    while not business(d,hol):d+=dt.timedelta(days=1)
    return d
def schedule(days,d):
    cand=sorted(dt.date(y,m,k) for y in range(d.year-1,d.year+2) for m,k in days)
    return max(q for q in cand if q<=d),min(q for q in cand if q>d)
def entitlement(entry,exit,ex,pay):
    req(entry<exit and ex<pay,"entitlement_order")
    got=entry<=ex<exit
    return (int(got and pay<=exit),int(got and pay>exit))
def cashflows(days,coupon,entry,exit,hol):
    paid=D(0);rec=D(0);np=nr=0
    for year in range(entry.year,exit.year+2):
        for m,k in sorted(days):
            q=dt.date(year,m,k)
            # A coupon more than 20 calendar days after exit cannot have an ex-date in this <=20d bound.
            # Actual bound is verified for coupons near the realized window; no distant data/calendar read.
            if q<entry or q>exit+dt.timedelta(days=20):continue
            pay=roll(q,hol);ex=shift(pay,-7,hol)
            req(1<=(q-ex).days<=20,"ex_nominal_bound")
            a,b=entitlement(entry,exit,ex,pay)
            paid+=coupon/D(2)*a;rec+=coupon/D(2)*b;np+=a;nr+=b
    return paid,rec,np,nr
def matched(candidates):
    # candidates [ID, modified duration, remaining maturity days, YTM percent]
    edges=[]
    for i,(x,dx,mx,yx) in enumerate(candidates):
        for z,dz,mz,yz in candidates[i+1:]:
            if abs(dx-dz)<=D(".5") and abs(mx-mz)<=730:
                a,b=sorted((x,z));edges.append((abs(dx-dz),abs(mx-mz),a,b))
    seen=set();pairs=[];lowgap=0;lookup={c[0]:c for c in candidates}
    for dd,md,x,z in sorted(edges):
        if x in seen or z in seen:continue
        seen.update((x,z))
        yx=lookup[x][3];yz=lookup[z][3]
        if abs(yx-yz)<D(".01"):lowgap+=1;continue
        h,l=(x,z) if yx>yz else (z,x)
        pairs.append((h,l,dd,md,abs(yx-yz)))
    return pairs,lowgap,len(candidates)-len(seen)
def random_end(month,h,l):
    a,b=sorted((h,l))
    k=f"{PAIR_SEED}|{month}|{a}|{b}".encode()
    return (a,b)[int.from_bytes(hashlib.sha256(k).digest()[:8],"big")%2]
def ret(entry,exit,paid,rec,bps):
    req(entry>0 and exit>0,"invalid_mark")
    c=D(bps)/D(10000);return (exit-entry+paid+rec-c*(entry+exit))/entry
def bootstrap(values):
    good=[v for v in values if v is not None];n=len(values)
    if len(good)<30:return None
    rng=random.Random(BOOT_SEED);samples=[]
    for _ in range(B):
        block=[]
        while len(block)<n:
            s=rng.randrange(n);block.extend(values[(s+j)%n] for j in range(BLOCK))
        arr=[v for v in block[:n] if v is not None]
        if not arr:return None
        samples.append(sum(arr)/len(arr))
    samples.sort();return [samples[49],samples[1949]]
def controls():
    h=set();e=dt.date(2013,3,1);p=dt.date(2013,3,12);x=dt.date(2013,3,5)
    req(entitlement(e,x,e,p)==(0,1),"buy_on_ex")
    req(entitlement(dt.date(2013,2,28),e,e,p)==(0,0),"sell_on_ex")
    req(entitlement(dt.date(2013,2,28),p,e,p)==(1,0),"cash_at_exit")
    req(entitlement(dt.date(2013,3,4),p,e,p)==(0,0),"buy_after_ex")
    req(roll(dt.date(2013,3,9),h)==dt.date(2013,3,11),"weekend_roll")
    req(shift(dt.date(2013,3,11),-7,h)==dt.date(2013,2,28),"seven_workdays")
    req(ret(D(100),D(100),D(0),D(0),5)==D("-.001"),"roundtrip_cost")
    req(ret(D(100),D(99),D(0),D(1),0)==0,"receivable_offsets_dirty")
    c=[("A",D(2),1000,D("1.0")),("B",D("2.2"),1100,D("1.1")),("C",D(4),2000,D(3))]
    req(matched(c)==matched(c[::-1]) and matched(c)[0][0][:2]==("B","A"),"pair_order")
    req(random_end("2013-02","A","B")==random_end("2013-02","B","A"),"random_pair_orientation")
    req(bootstrap([0.0]*46)==[0.0,0.0],"block_zero")
    req(cashflows({(3,12),(9,12)},D(4),dt.date(2013,2,28),dt.date(2013,3,5),h)==(D(0),D(2),0,1),"coupon_once_receivable")
    print(json.dumps({"controls":12,"status":"PASS","private_reads":0,"source_gets":0}))
def main(a):
    import xlrd
    # Pin trusted prior pure-function module before importing its exact bytes; no arbitrary extension.
    pin(a.contract,"contract");spec=importlib.util.spec_from_file_location("fixed_dmo_contract",a.contract)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);pin(a.contract,"contract")
    def book(path,key):
        return xlrd.open_workbook(file_contents=pin(path,key),on_demand=True,ignore_workbook_corruption=False)
    def dat(c,b):
        if c.ctype==xlrd.XL_CELL_DATE:return xlrd.xldate_as_datetime(c.value,b.datemode).date()
        if c.ctype==xlrd.XL_CELL_TEXT:
            for f in ("%d/%m/%Y","%d-%b-%Y","%d %b %Y","%Y-%m-%d"):
                try:return dt.datetime.strptime(c.value.strip(),f).date()
                except ValueError:pass
        return None
    def ident(c):
        if c.ctype!=xlrd.XL_CELL_TEXT:return None
        x=c.value.strip().upper()
        if not re.fullmatch(r"GB[A-Z0-9]{9}[0-9]",x):return None
        d="".join(str(ord(k)-55) if k.isalpha() else k for k in x)
        if sum((int(k) if i%2==0 else (int(k)*2)//10+(int(k)*2)%10) for i,k in enumerate(d[::-1]))%10:return None
        return x
    def number(c):
        if c.ctype!=xlrd.XL_CELL_NUMBER:return None
        x=D(str(c.value));return x if x.is_finite() else None
    cb=book(a.calendar,"calendar");req(cb.nsheets==1,"calendar_sheet")
    cs=cb.sheet_by_index(0);req(cs.ncols==1 and any(str(cs.cell_value(i,0)).strip()=="UK BANK HOLIDAYS" for i in range(min(10,cs.nrows))),"calendar_header")
    dates=[]
    for i in range(cs.nrows):
        q=dat(cs.cell(i,0),cb)
        if q is not None and START<=q<=END:dates.append(q)
    supplied=json.loads(pin(a.selected,"selected"))
    req(isinstance(supplied,list) and len(supplied)==33 and all(isinstance(x,str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}",x) for x in supplied),"calendar_selected_schema")
    req(sorted(q.isoformat() for q in dates)==supplied and len(set(dates))==33,"calendar_selected_independent")
    hol=set(dates);req(all(sum(q.year==y for q in hol)==8 for y in range(2013,2017)) and sum(q.year==2017 for q in hol)==1,"calendar_counts")
    cb.release_resources()
    # Verify the fixed 20-calendar-day bound for every possible rolled payment in the covered interior.
    for k in range((END-START).days+1):
        q=START+dt.timedelta(days=k)
        if q<START+dt.timedelta(days=21) or q>END-dt.timedelta(days=7):continue
        pay=roll(q,hol);ex=shift(pay,-7,hol)
        req(1<=(q-ex).days<=20,"calendar_ex_bound_not_proven")
    # Precalculate entire monthly reference/settlement clock without market values.
    months=[]
    for y in range(2013,2017):
        for m in range(1,13):
            if (y,m)<(2013,2) or (y,m)>(2016,12):continue
            s=roll(dt.date(y,m,1),hol);en=shift(s,2,hol);settle=shift(en,1,hol)
            months.append((f"{y:04d}-{m:02d}",s,en,settle))
    req(len(months)==47,"month_count")
    query_dates={COB}
    for _,s,en,_ in months:query_dates.update((s,en))
    b=book(a.d1a,"d1a");s=b.sheet_by_index(0)
    req(b.nsheets==1 and (s.nrows,s.ncols)==(97,9) and s.cell_value(0,2).strip()=="GILTS IN ISSUE ON 02 JANUARY 2013","d1a_structure")
    heads=[(8,"Conventional Gilts"),(53,"Index-linked Gilts (3-month Indexation Lag)"),(70,"Index-linked Gilts (8-month Indexation Lag)"),(79,'Undated Gilts (non "rump")'),(83,'"Rump" Gilts')]
    req(all(" ".join(s.cell_value(i,0).split())==k and s.cell_value(i,1).strip()=="ISIN Code" for i,k in heads),"d1a_classes")
    ids={};all_ids=set()
    for j,(start,_) in enumerate(heads):
        stop=heads[j+1][0] if j+1<len(heads) else s.nrows
        for i in range(start+1,stop):
            x=ident(s.cell(i,1))
            if x is None:continue
            req(x not in all_ids,"d1a_duplicate");all_ids.add(x)
            if j==0:ids[x]=i
    req(len(ids)==38 and len(all_ids)==69,"d1a_identity_counts")
    # Initial admission uses ONLY January 2 snapshot and same-day prices.
    bp=book(a.p2013,"2013");sp=bp.sheet_by_index(0)
    def header(sheet):
        req(all(" ".join(str(sheet.cell_value(4,i)).split())==v for i,v in enumerate(HEADERS)),"reference_header")
    header(sp)
    init={}
    for i in range(5,sp.nrows-3):
        if dat(sp.cell(i,3),bp)!=COB:continue
        x=ident(sp.cell(i,1))
        if x:
            req(x not in init,"initial_price_duplicate");init[x]=i
    req(len(init)==241 and all_ids<=set(init),"initial_match_counts")
    contracts={};reject=collections.Counter()
    def price_trip(sheet,i):
        return tuple(number(sheet.cell(i,k)) for k in (4,5,6))
    def price_ok(coupon,past,nxt,settle,ex,trip):
        clean,dirty,ai=trip
        if any(v is None for v in trip) or clean<=0 or dirty<=0:return False
        predicted=mod.accrued(coupon,past,nxt,settle,ex)
        return (abs(clean-mod.quant(clean,mod.Q2))<=TOL and abs(predicted-ai)<=TOL and
                abs(mod.quant(clean+ai)-dirty)<=TOL and abs(mod.quant(clean+predicted)-dirty)<=TOL)
    for x,r in ids.items():
        maturity=dat(s.cell(r,2),b);issue=dat(s.cell(r,3),b);ex=dat(s.cell(r,5),b)
        if maturity is None or issue is None or ex is None or not issue<=COB<INIT_SETTLE<maturity or dat(sp.cell(init[x],2),bp)!=maturity:
            reject["contract_dates_or_maturity_mismatch"]+=1;continue
        coupon=mod.coupon_name(s.cell_value(r,0),maturity)
        if coupon is None:reject["issuer_coupon_name_unsupported"]+=1;continue
        days=mod.dividend_days(s.cell_value(r,4))
        if days is None or (maturity.month,maturity.day) not in days:reject["dividend_cycle_unsupported"]+=1;continue
        past,nxt=schedule(days,INIT_SETTLE)
        if (past-issue).days<366:reject["first_coupon_regular_not_established"]+=1;continue
        if not past<=ex<nxt or ex.weekday()>=5 or not 1<=(nxt-ex).days<=20:
            reject["observed_ex_date_not_bound_to_period"]+=1;continue
        if not price_ok(coupon,past,nxt,INIT_SETTLE,ex,price_trip(sp,init[x])):
            reject["initial_quote_or_arithmetic_failed"]+=1;continue
        contracts[x]=(maturity,coupon,days,ex,nxt)
    req(len(contracts)==33 and sum(reject.values())==5 and reject["first_coupon_regular_not_established"]==5,"prior_33_cohort_exact_reproduction")
    # Only explicit initial issuer ex-date is observed; compare derived independently, never change rule.
    eligible={};calendar_reject=collections.Counter()
    for x,(mat,c,days,observed,nxt) in contracts.items():
        try:
            predicted=shift(roll(nxt,hol),-7,hol)
        except Hold:
            calendar_reject["initial_ex_outside_calendar"]+=1;continue
        if predicted!=observed:
            calendar_reject["initial_ex_mismatch"]+=1;continue
        eligible[x]=(mat,c,days)
    b.release_resources()
    # Future reference values read only for pre-locked initial cohort and pre-locked calendar dates.
    prices={};calendar_counts={}
    for year,path in ((2013,a.p2013),(2014,a.p2014),(2015,a.p2015),(2016,a.p2016)):
        if year==2013:pb,ps=bp,sp
        else:pb=book(path,str(year));ps=pb.sheet_by_index(0);header(ps)
        seen_dates=set()
        for i in range(5,ps.nrows-3):
            q=dat(ps.cell(i,3),pb)
            if q is None:continue
            req(q.year==year,"price_year")
            seen_dates.add(q)
            if q not in query_dates or q==COB:continue
            x=ident(ps.cell(i,1))
            if x not in eligible:continue
            key=(q,x);req(key not in prices,"future_price_duplicate")
            prices[key]=(dat(ps.cell(i,2),pb),price_trip(ps,i),number(ps.cell(i,7)),number(ps.cell(i,8)))
        start=dt.date(year,1,1);end=dt.date(year,12,31)
        expected={start+dt.timedelta(days=i) for i in range((end-start).days+1) if business(start+dt.timedelta(days=i),hol)}
        req(len(expected)==253 and expected==seen_dates,"reference_calendar_coverage")
        calendar_counts[str(year)]=len(expected);pb.release_resources()
    reports=[];values={bps:{arm:[] for arm in ARMS} for bps in COSTS}
    diagnostics=collections.Counter();pair_count=0;duration_dif=[];mat_dif=[];yield_dif=[]
    for j,(month,signal,entry,ens) in enumerate(months[:-1]):
        _,_,exit,exs=months[j+1]
        candidates=[];reason=collections.Counter()
        for x,(mat,c,days) in eligible.items():
            if (mat-exs).days<30:
                reason["known_maturity_buffer"]+=1;continue
            z=prices.get((signal,x))
            if z is None or z[0]!=mat or z[2] is None or z[3] is None or z[3]<=0:
                reason["signal_missing_or_invalid"]+=1;continue
            candidates.append((x,z[3],(mat-signal).days,z[2]))
        pairs,lowgap,unmatched=matched(candidates)
        # Explicitly freeze mapping prior to any entry/exit values being used.
        locked=tuple((h,l,dd,md,g,random_end(month,h,l)) for h,l,dd,md,g in pairs)
        pair_count+=len(locked)
        duration_dif.extend([float(t[2]) for t in locked]);mat_dif.extend([t[3] for t in locked]);yield_dif.extend([float(t[4]) for t in locked])
        complete=[];invalid=collections.Counter()
        for h,l,dd,md,g,r in locked:
            outcomes={}
            for x in (h,l):
                mat,c,days=eligible[x];a1=prices.get((entry,x));a2=prices.get((exit,x))
                if a1 is None or a2 is None or a1[0]!=mat or a2[0]!=mat:
                    invalid["endpoint_missing_or_contract_mismatch"]+=1;continue
                try:
                    ok=True
                    for z,settle in ((a1,ens),(a2,exs)):
                        past,nxt=schedule(days,settle);ex=shift(roll(nxt,hol),-7,hol)
                        req(1<=(nxt-ex).days<=20,"endpoint_ex_bound")
                        if not price_ok(c,past,nxt,settle,ex,z[1]):ok=False
                    if not ok:invalid["endpoint_quoted_contract_mismatch"]+=1;continue
                    paid,rec,np,nr=cashflows(days,c,ens,exs,hol)
                except Hold:
                    invalid["endpoint_calendar_or_contract_unknown"]+=1;continue
                outcomes[x]={bps:ret(a1[1][1],a2[1][1],paid,rec,bps) for bps in COSTS}
                diagnostics["paid_coupon_events"]+=np;diagnostics["receivable_coupon_events"]+=nr
            if len(outcomes)!=2:continue
            complete.append({bps:{"HIGH":outcomes[h][bps],"LOW":outcomes[l][bps],"EQUAL":(outcomes[h][bps]+outcomes[l][bps])/D(2),"RANDOM":outcomes[r][bps]} for bps in COSTS})
        # A single failed locked pair makes the entire month's return unavailable; no post-hoc shrinking the basket.
        valid=bool(locked) and len(complete)==len(locked)
        for bps in COSTS:
            for arm in ARMS:
                values[bps][arm].append(float(sum(t[bps][arm] for t in complete)/len(complete)) if valid else None)
        reports.append({"month":month,"signal_candidates":len(candidates),"signal_exclusions":dict(reason),"unmatched_identities":unmatched,"low_yield_gap_pairs":lowgap,"locked_pairs":len(locked),"complete_pairs":len(complete),"incomplete_endpoint_legs":dict(invalid),"whole_month_complete":valid})
    req(len(reports)==46,"planned_months")
    n=sum(r["whole_month_complete"] for r in reports)
    def mean(v):
        a=[x for x in v if x is not None];return sum(a)/len(a) if a else None
    summary={}
    for bps in COSTS:
        h,l,e,r=(values[bps][arm] for arm in ARMS)
        diff=[a-b if a is not None and b is not None else None for a,b in zip(h,e)]
        summary[str(bps)]={"mean":{arm:mean(values[bps][arm]) for arm in ARMS},"negative_months":{arm:sum(x<0 for x in values[bps][arm] if x is not None) for arm in ARMS},"high_minus_equal_mean":mean(diff),"high_minus_equal_block_ci":bootstrap(diff)}
    d=summary["5"]
    status="HOLD_COVERAGE_OR_UNCERTAINTY" if n<30 or d["high_minus_equal_block_ci"] is None else ("SUPPORT_SCOPED_DESCRIPTIVE" if d["high_minus_equal_mean"]>=.0005 and d["high_minus_equal_block_ci"][0]>0 else "NOT_SUPPORTED_SCOPED_DESCRIPTIVE")
    out={"status":status,"planned_months":46,"complete_months":n,"incomplete_months":46-n,"initial_fixed_33":len(contracts),"initial_calendar_admitted":len(eligible),"initial_calendar_exclusions":dict(calendar_reject),"initial_prior_exclusions":dict(reject),"calendar_counts":calendar_counts,"locked_pairs_total":pair_count,"matched_duration_difference_mean_years":mean(duration_dif),"matched_maturity_difference_mean_days":mean(mat_dif),"matched_yield_gap_mean_percentage_points":mean(yield_dif),"coupon_events_checked_endpoint_legs_including_incomplete_months":dict(diagnostics),"month_coverage":reports,"complete_month_aggregate_returns":summary,"source_sha256":PINS,"monthly_ticket_return_unit":"fraction, no compounding, no reinvestment, reference dirty marks","raw_rows_output":0,"real_orders":0,"esa":False,"independent_oos":False}
    print(json.dumps(out,sort_keys=True,indent=2,allow_nan=False))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--control",action="store_true")
    for k in ("contract","d1a","calendar","selected","p2013","p2014","p2015","p2016"):p.add_argument("--"+k)
    a=p.parse_args()
    try:
        args=[getattr(a,k) for k in ("contract","d1a","calendar","selected","p2013","p2014","p2015","p2016")]
        if a.control:
            req(not any(args),"control_no_private_inputs");controls()
        else: req(all(args),"eight_private_pinned_inputs");main(a)
    except Hold as e:print(json.dumps({"status":"HOLD","reason":str(e)}));sys.exit(2)
    except Exception as e:print(json.dumps({"status":"HOLD_RUNTIME","exception_type":type(e).__name__}));sys.exit(2)
