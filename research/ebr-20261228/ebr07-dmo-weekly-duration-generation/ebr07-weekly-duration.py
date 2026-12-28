"""EBR07/04 fixed weekly conventional-gilt duration-exposure discovery, private inputs."""
import argparse,collections,datetime as dt,decimal as de,hashlib,importlib.metadata,importlib.util,json,math,os,pathlib,random,re,stat,statistics,sys
sys.dont_write_bytecode=True
D=de.Decimal;de.getcontext().prec=36
COB=dt.date(2013,1,2);INIT_SETTLE=dt.date(2013,1,3);START=dt.date(2013,1,1);END=dt.date(2017,1,31)
TOL=D(".000001");LIMIT=131072;BOOT_N=2000;BLOCK=8;BOOT_SEED=202612280704;SEEDS=tuple(range(20261228070,20261228078));COSTS=(0,5,10,25);FEATURES=("LEVEL20","LEVEL60","SLOPE20","SLOPE60","REL_RETURN20","REL_RETURN60")
PINS={"contract":"4f01c92429fac670d4705f70bc369c0a133651556ba0a3904731c03bc5ffef27","d1a":"b8c5e51912124758a82e98ad42e3fc9f0a5bea84cd6fdfed490d2e59ab3fad8a","calendar":"0b3741609f37adf9d1bd2d2f322e7dc494f1594f937c2dda7283c539695f2e6a","selected":"7a0f4e103d99ddc050816ee31d1e6368d518374ebbe161256154dfd85ce6366c","2013":"39d74ea51de60e1279fe47c30470b2e39dd9152d5e2cc1d4e7aa192e72f0eb58","2014":"a9e081b5c33decb22347f3d5c5f080bfe0fe85e793c9a967f94dcb7897994685","2015":"1653e2566577bbfe5ad3ad1ec58536729f75be7daefc350d74f8a3c0671c2069","2016":"6e00b4dd3be2b45440b82e42db286c3402ea7526dbd5a16d0bcdae51ef5a6127"}
PINS["holding_module"]="c4dcbfaa4dc82b5795f3588e232b55ed4bcf0f15731df586684030457dade053"
HEADERS=["Gilt Name","ISIN Code","Redemption Date","Close of Business Date","Clean Price (£)","Dirty Price (£)","Accrued Interest (£)","Yield (%)","Modified Duration"]
SCHEMA="ebr07-weekly-duration-panel-v1"
class Hold(Exception):pass
def req(c,k):
    if not c:raise Hold(k)
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(path,key):
    b=pathlib.Path(path).read_bytes();req(sha(b)==PINS[key],"SOURCE_PIN_"+key);return b
def bus(d,h):
    req(START<=d<=END,"CALENDAR_SCOPE");return d.weekday()<5 and d not in h
def roll(d,h):
    while not bus(d,h):d+=dt.timedelta(days=1)
    return d
def shift(d,n,h):
    step=1 if n>=0 else -1
    while n:
        d+=dt.timedelta(days=step)
        if bus(d,h):n-=step
    return d
def sched(days,d):
    g=sorted(dt.date(y,m,k) for y in range(d.year-1,d.year+2) for m,k in days)
    return max(q for q in g if q<=d),min(q for q in g if q>d)
def annual_dates(year,hol):
    a=dt.date(year,1,1);z=dt.date(year,12,31)
    return [a+dt.timedelta(days=i) for i in range((z-a).days+1) if bus(a+dt.timedelta(days=i),hol)]
def capture(contract,holding_module,d1a,calendar,selected,p2013,p2014,p2015,p2016):
    import xlrd
    pin(contract,"contract");spec=importlib.util.spec_from_file_location("fixed_dmo_contract",contract)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);pin(contract,"contract")
    pin(holding_module,"holding_module");hspec=importlib.util.spec_from_file_location("fixed_dmo_holding",holding_module)
    holdmod=importlib.util.module_from_spec(hspec);hspec.loader.exec_module(holdmod);pin(holding_module,"holding_module")
    def book(path,key):return xlrd.open_workbook(file_contents=pin(path,key),on_demand=True,ignore_workbook_corruption=False)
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
    cb=book(calendar,"calendar");req(cb.nsheets==1,"CALENDAR_SHEET")
    cs=cb.sheet_by_index(0);req(cs.ncols==1 and any(str(cs.cell_value(i,0)).strip()=="UK BANK HOLIDAYS" for i in range(min(10,cs.nrows))),"CALENDAR_HEADER")
    dates=[]
    for i in range(cs.nrows):
        q=dat(cs.cell(i,0),cb)
        if q is not None and START<=q<=END:dates.append(q)
    supplied=json.loads(pin(selected,"selected"))
    req(type(supplied) is list and len(supplied)==33 and sorted(q.isoformat() for q in dates)==supplied and len(set(dates))==33,"CALENDAR_SELECTION")
    hol=set(dates);req(all(sum(q.year==y for q in hol)==8 for y in range(2013,2017)) and sum(q.year==2017 for q in hol)==1,"CALENDAR_COUNTS")
    cb.release_resources()
    year_dates={y:annual_dates(y,hol) for y in range(2013,2017)}
    req(all(len(v)==253 for v in year_dates.values()),"BUSINESS_COUNTS")
    all_dates=sum((year_dates[y] for y in range(2013,2017)),[]);req(len(all_dates)==1012 and all_dates[0]==COB,"FIXED_CLOCK")
    b=book(d1a,"d1a");s=b.sheet_by_index(0)
    req(b.nsheets==1 and (s.nrows,s.ncols)==(97,9) and s.cell_value(0,2).strip()=="GILTS IN ISSUE ON 02 JANUARY 2013","D1A_STRUCTURE")
    heads=[(8,"Conventional Gilts"),(53,"Index-linked Gilts (3-month Indexation Lag)"),(70,"Index-linked Gilts (8-month Indexation Lag)"),(79,'Undated Gilts (non "rump")'),(83,'"Rump" Gilts')]
    req(all(" ".join(s.cell_value(i,0).split())==k and s.cell_value(i,1).strip()=="ISIN Code" for i,k in heads),"D1A_CLASSES")
    ids={};all_ids=set()
    for j,(start,_) in enumerate(heads):
        stop=heads[j+1][0] if j+1<len(heads) else s.nrows
        for i in range(start+1,stop):
            x=ident(s.cell(i,1))
            if x is None:continue
            req(x not in all_ids,"D1A_DUPLICATE");all_ids.add(x)
            if j==0:ids[x]=i
    req(len(ids)==38 and len(all_ids)==69,"D1A_COUNTS")
    bp=book(p2013,"2013");sp=bp.sheet_by_index(0)
    def header(sheet):
        req(all(" ".join(str(sheet.cell_value(4,i)).split())==v for i,v in enumerate(HEADERS)),"PRICE_HEADER")
    header(sp);initial={}
    for i in range(5,sp.nrows-3):
        if dat(sp.cell(i,3),bp)!=COB:continue
        x=ident(sp.cell(i,1))
        if x:
            req(x not in initial,"INITIAL_DUPLICATE");initial[x]=i
    req(len(initial)==241 and all_ids<=set(initial),"INITIAL_MATCH")
    contracts={};reject=collections.Counter()
    for x,r in ids.items():
        maturity=dat(s.cell(r,2),b);issue=dat(s.cell(r,3),b);ex=dat(s.cell(r,5),b)
        if maturity is None or issue is None or ex is None or not issue<=COB<INIT_SETTLE<maturity or dat(sp.cell(initial[x],2),bp)!=maturity:
            reject["dates"]+=1;continue
        coupon=mod.coupon_name(s.cell_value(r,0),maturity)
        if coupon is None:reject["name"]+=1;continue
        days=mod.dividend_days(s.cell_value(r,4))
        if days is None or (maturity.month,maturity.day) not in days:reject["cycle"]+=1;continue
        past,nxt=sched(days,INIT_SETTLE)
        if (past-issue).days<366:reject["first_coupon"]+=1;continue
        if not past<=ex<nxt or ex.weekday()>=5 or not 1<=(nxt-ex).days<=20:reject["ex"]+=1;continue
        clean,dirty,ai=(number(sp.cell(initial[x],i)) for i in (4,5,6))
        if any(v is None for v in (clean,dirty,ai)) or clean<=0 or dirty<=0:reject["price"]+=1;continue
        predicted=mod.accrued(coupon,past,nxt,INIT_SETTLE,ex)
        ok=abs(clean-mod.quant(clean,mod.Q2))<=TOL and abs(predicted-ai)<=TOL and abs(mod.quant(clean+ai)-dirty)<=TOL and abs(mod.quant(clean+predicted)-dirty)<=TOL
        if not ok:reject["arithmetic"]+=1;continue
        req(shift(roll(nxt,hol),-7,hol)==ex,"INITIAL_CALENDAR_CONTRACT")
        contracts[x]=(maturity,coupon,days,number(sp.cell(initial[x],8)))
    req(len(contracts)==33 and dict(reject)=={"first_coupon":5},"PRIOR33_REPRODUCTION")
    b.release_resources()
    fixed={x:m for x,m in contracts.items() if m[0]>END}
    req(len(fixed)==24 and all(z[3] is not None and z[3]>0 for z in fixed.values()),"FIXED24_DURATION")
    ranked=sorted(fixed,key=lambda x:(fixed[x][3],x));groups={"SHORT":tuple(ranked[:12]),"LONG":tuple(ranked[12:])}
    # Every date and basket identity is assigned using original inception facts and known calendar.
    weeks=collections.defaultdict(list)
    for d in all_dates:weeks[d.isocalendar()[:2]].append(d)
    signals=[max(weeks[k]) for k in sorted(weeks)]
    plan=[];needed=set()
    for j,S in enumerate(signals[:-1]):
        split="DEV" if dt.date(2013,4,1)<=S<=dt.date(2013,11,30) else "EVAL" if dt.date(2014,1,1)<=S<=dt.date(2016,11,30) else None
        if split is None:continue
        F=shift(S,-2,hol);old20=shift(F,-20,hol);old60=shift(F,-60,hol);E=shift(S,2,hol);X=shift(signals[j+1],2,hol)
        req(START<=old60<old20<F<S<E<X<=END and shift(F,1,hol)<S,"PLAN_CLOCK")
        ens=shift(E,1,hol);exs=shift(X,1,hol)
        req(ens<exs and all(m[0]>exs for m in fixed.values()),"PREKNOWN_MATURITY")
        plan.append((split,S,F,old20,old60,E,X));needed.update((F,old20,old60,E,X))
    evplans=[p for p in plan if p[0]=="EVAL"];devplans=[p for p in plan if p[0]=="DEV"]
    req(len(devplans)>=30 and len(evplans)>=140 and shift(devplans[-1][-1],3,hol)<evplans[0][1],"PLAN_SPLIT_MATURITY")
    # Read only quote fields on fixed predeclared dates and initial-only fixed members.
    quotes={};invalid=collections.Counter()
    for y,path in ((2013,p2013),(2014,p2014),(2015,p2015),(2016,p2016)):
        if y==2013:pb,ps=bp,sp
        else:pb=book(path,str(y));ps=pb.sheet_by_index(0);header(ps)
        seen=set();seen_dates=set()
        for i in range(5,ps.nrows-3):
            q=dat(ps.cell(i,3),pb)
            if q is None:continue
            req(q.year==y,"PRICE_YEAR");seen_dates.add(q)
            if q not in needed:continue
            x=ident(ps.cell(i,1))
            if x not in fixed:continue
            key=(q,x);req(key not in seen,"FIXED_MEMBER_DUPLICATE");seen.add(key)
            mat=dat(ps.cell(i,2),pb);yield_pct=number(ps.cell(i,7));trip=tuple(number(ps.cell(i,k)) for k in (4,5,6))
            if mat!=fixed[x][0] or yield_pct is None or abs(yield_pct)>100:
                invalid["yield_or_maturity"]+=1;continue
            quotes[key]=(yield_pct,trip)
        req(seen_dates==set(year_dates[y]),"REFERENCE_CLOCK")
        pb.release_resources()
    markcache={};ticketcache={};counts=collections.Counter()
    def valid_mark(date,x):
        key=(date,x)
        if key in markcache:return markcache[key]
        q=quotes.get(key);result=None
        if q is not None:
            mat,c,days,_=fixed[x];settle=shift(date,1,hol)
            clean,dirty,ai=q[1]
            try:
                if all(z is not None for z in (clean,dirty,ai)) and clean>0 and dirty>0:
                    past,nxt=sched(days,settle);ex=shift(roll(nxt,hol),-7,hol)
                    pred=mod.accrued(c,past,nxt,settle,ex)
                    if 1<=(nxt-ex).days<=20 and all(e<=TOL for e in (abs(clean-mod.quant(clean,mod.Q2)),abs(pred-ai),abs(mod.quant(clean+ai)-dirty),abs(mod.quant(clean+pred)-dirty))):result=dirty
            except (Hold,mod.Hold,ValueError):pass
        markcache[key]=result
        return result
    def ticket(start,end,x):
        key=(start,end,x)
        if key in ticketcache:return ticketcache[key]
        a=valid_mark(start,x);z=valid_mark(end,x);result=None
        if a is not None and z is not None:
            try:
                mat,c,days,_=fixed[x];ens=shift(start,1,hol);exs=shift(end,1,hol);req(ens<exs<mat,"TICKET_MATURITY")
                paid,rec,np,nr=holdmod.cashflows(days,c,ens,exs,hol)
                result=tuple(float(holdmod.ret(a,z,paid,rec,bp)) for bp in COSTS)
                counts["coupon_cash_events"]+=np;counts["coupon_receivable_events"]+=nr
            except (Hold,mod.Hold,holdmod.Hold,ValueError):pass
        ticketcache[key]=result
        return result
    def basket_tickets(start,end):
        out={}
        for name,members in groups.items():
            a=[ticket(start,end,x) for x in members]
            if any(v is None for v in a):return None
            out[name]=[math.fsum(v[i] for v in a)/12 for i in range(4)]
        return out
    def yield_level(d):
        a=[quotes.get((d,x)) for x in ranked]
        if any(z is None for z in a):return None
        return statistics.median(z[0] for z in a)
    def yield_slope(d):
        vals={name:[quotes.get((d,x)) for x in members] for name,members in groups.items()}
        if any(z is None for a in vals.values() for z in a):return None
        return statistics.median(z[0] for z in vals["LONG"])-statistics.median(z[0] for z in vals["SHORT"])
    rows=[]
    for split,S,F,old20,old60,E,X in plan:
        level=[yield_level(d) for d in (F,old20,old60)];slope=[yield_slope(d) for d in (F,old20,old60)]
        r20=basket_tickets(old20,F);r60=basket_tickets(old60,F)
        fv=None
        if all(x is not None for x in level+slope) and r20 is not None and r60 is not None:
            fv=[float(level[0]-level[1]),float(level[0]-level[2]),float(slope[0]-slope[1]),float(slope[0]-slope[2]),r20["LONG"][0]-r20["SHORT"][0],r60["LONG"][0]-r60["SHORT"][0]]
        target=basket_tickets(E,X)
        rows.append({"split":split,"signal":S.isoformat(),"latest_feature":F.isoformat(),"entry_mark":E.isoformat(),"exit_mark":X.isoformat(),"features":fv,"returns":target})
    hold=basket_tickets(evplans[0][-2],evplans[-1][-1])
    out={"schema":SCHEMA,"source_sha256":PINS,"fixed_members":24,"basket_counts":{"SHORT":12,"LONG":12},"planned_weeks":{"DEV":len(devplans),"EVAL":len(evplans)},"fixed_holder_return":hold,"coupon_event_counts_unique_computed_tickets":dict(counts),"invalid_quote_counts":dict(invalid),"rows":rows}
    validate_panel(out);return out
def finite(x):
    return type(x) in (int,float) and abs(x)<=10000 and math.isfinite(x)
def validate_returns(v):
    if v is None:return
    req(type(v) is dict and set(v)=={"SHORT","LONG"} and all(type(z) is list and len(z)==4 and all(finite(x) for x in z) and all(z[i]>=z[i+1]-1e-12 for i in range(3)) for z in v.values()),"RETURN_FIELDS")
def validate_panel(panel):
    req(type(panel) is dict and set(panel)=={"schema","source_sha256","fixed_members","basket_counts","planned_weeks","fixed_holder_return","coupon_event_counts_unique_computed_tickets","invalid_quote_counts","rows"},"PANEL_FIELDS")
    req(panel["schema"]==SCHEMA and panel["source_sha256"]==PINS and panel["fixed_members"]==24 and panel["basket_counts"]=={"SHORT":12,"LONG":12},"PANEL_ID")
    for k in ("coupon_event_counts_unique_computed_tickets","invalid_quote_counts"):
        req(type(panel[k]) is dict and all(type(v) is int and v>=0 for v in panel[k].values()),"PANEL_COUNTS")
    validate_returns(panel["fixed_holder_return"]);rows=panel["rows"];req(type(rows) is list and 170<=len(rows)<=240,"PLAN_BOUNDS")
    prior=None;counts=collections.Counter()
    for row in rows:
        req(type(row) is dict and set(row)=={"split","signal","latest_feature","entry_mark","exit_mark","features","returns"},"ROW_FIELDS")
        S,F,E,X=(dt.date.fromisoformat(row[k]) for k in ("signal","latest_feature","entry_mark","exit_mark"))
        req(START<=F<S<E<X<=END and (prior is None or S>prior),"ROW_CLOCK");prior=S
        label=row["split"];req((label=="DEV" and dt.date(2013,4,1)<=S<=dt.date(2013,11,30)) or (label=="EVAL" and dt.date(2014,1,1)<=S<=dt.date(2016,11,30)),"ROW_SPLIT")
        counts[label]+=1;v=row["features"];req(v is None or (type(v) is list and len(v)==6 and all(finite(x) for x in v)),"FEATURES");validate_returns(row["returns"])
    req(dict(counts)==panel["planned_weeks"] and counts["DEV"]>=30 and counts["EVAL"]>=140,"PLAN_COUNTS")
    raw=canon(panel);req(len(raw)<=LIMIT,"PANEL_LIMIT");return sha(raw)
def universe():
    return tuple((i,a) for i in range(6) for a in (-1,1))+tuple((i,a,j,b) for i in range(6) for j in range(i+1,6) for a in (-1,1) for b in (-1,1))
PRIOR=((0,-1),(1,-1),(2,-1),(3,-1),(0,-1,2,-1),(1,-1,3,-1))
def draw(seed):
    u=list(universe());random.Random(seed).shuffle(u)
    generic=tuple(u[:12]);guided=PRIOR+tuple(x for x in u if x not in PRIOR)[:6]
    req(len(set(generic))==len(set(guided))==12 and len(universe())==72,"CANDIDATE_BUDGET")
    return guided,generic
def action(ast,f):
    if ast is None:return "CASH"
    if f is None:return None
    a=f[ast[0]]*ast[1]
    if len(ast)==4:
        b=f[ast[2]]*ast[3]
        if a*b<=0:return "CASH"
    return "LONG" if a>0 else "SHORT" if a<0 else "CASH"
def score(ast,row,cost_index):
    a=action(ast,row["features"]);r=row["returns"]
    if a is None or r is None:return None
    return 0. if a=="CASH" else r[a][cost_index]
def mean(a):return math.fsum(a)/len(a)
def pct(a,p):
    v=sorted(a);x=(len(v)-1)*p;i=int(x);return v[i]+(v[min(i+1,len(v)-1)]-v[i])*(x-i)
def ci(d):
    rng=random.Random(BOOT_SEED);n=len(d);out=[]
    for _ in range(BOOT_N):
        ix=[]
        while len(ix)<n:
            s=rng.randrange(n);ix.extend((s+j)%n for j in range(BLOCK))
        v=[d[i] for i in ix[:n] if d[i] is not None]
        if not v:return None
        out.append(mean(v))
    return [pct(out,.025),pct(out,.975)]
def choose(candidates,dev,cache):
    for x in candidates:
        if x not in cache:cache[x]=mean([score(x,r,1) for r in dev])
    valid=[(cache[x],x) for x in candidates if cache[x]>0]
    return sorted(valid,key=lambda z:(-z[0],z[1]))[0][1] if valid else None
def reversed_ast(ast):
    if ast is None:return None
    return tuple(-v if i%2 else v for i,v in enumerate(ast))
def target_l1(actions):
    if any(a is None for a in actions):return None
    prev="CASH";s=0
    for a in actions:
        if a!=prev:s+=1 if "CASH" in (a,prev) else 2
        prev=a
    return s+(prev!="CASH")
def evaluate(panel):
    digest=validate_panel(panel);dev=[r for r in panel["rows"] if r["split"]=="DEV"];ev=[r for r in panel["rows"] if r["split"]=="EVAL"]
    valid_dev=[r for r in dev if r["features"] is not None and r["returns"] is not None]
    valid_ev=[r for r in ev if r["features"] is not None and r["returns"] is not None]
    base={"schema":"ebr07-weekly-duration-aggregate-v1","source_sha256":PINS,"panel_sha256":digest,"planned":{"dev":len(dev),"eval":len(ev)},"complete":{"dev":len(valid_dev),"eval":len(valid_ev)},"budgets":{"arms":2,"replicates":8,"unique_attempts_each":12,"universe":72},"fixed_holder_reference":panel["fixed_holder_return"],"status":None,"discovery":None,"results":None,"primary":None,"raw_rows_public":0,"real_orders":0,"esa":False,"independent_oos":False}
    if len(valid_dev)*5<len(dev)*4 or len(valid_ev)*5<len(ev)*4:
        base["status"]="HOLD_COVERAGE";return base
    cache={};selected={"KNOWLEDGE":[],"UNIFORM":[]};hist=[];all_slots=set()
    for sd in SEEDS:
        guided,generic=draw(sd)
        for arm,ls in (("KNOWLEDGE",guided),("UNIFORM",generic)):
            nom=choose(ls,valid_dev,cache);selected[arm].append(nom);all_slots.update(ls)
            behavior={tuple(action(x,r["features"]) for r in dev) for x in ls}
            hist.append({"seed":sd,"arm":arm,"attempts":12,"distinct_dev_behavior":len(behavior),"selected":list(nom) if nom else None,"selected_dev_net5":cache[nom] if nom else 0.})
    req(len(cache)==len(all_slots),"CACHE_IDENTITY")
    base["discovery"]={"slots":hist,"union_unique_structures":len(all_slots),"actual_cached_dev_scores":len(cache),"same_nominee_replicates":sum(a==b for a,b in zip(selected["KNOWLEDGE"],selected["UNIFORM"]))}
    # Selection is now fixed. Evaluation outcomes have never been used for scores or choices.
    seq={arm:[tuple(action(x,r["features"]) for x in selected[arm]) for r in ev] for arm in selected}
    same=all(a==b for a,b in zip(seq["KNOWLEDGE"],seq["UNIFORM"]))
    base["discovery"]["all_eval_actions_same_per_seed"]=same
    # Independent weekly reset tickets; same complete-week calendar in every comparison.
    arms=("KNOWLEDGE","UNIFORM","REVERSE_KNOWLEDGE","SHORT","LONG","EQUAL","CASH")
    values={str(c):{arm:[] for arm in arms} for c in COSTS}
    for r in ev:
        valid=r["features"] is not None and r["returns"] is not None
        for k,c in enumerate(COSTS):
            z=values[str(c)]
            if not valid:
                for arm in arms:z[arm].append(None)
                continue
            a,b=(mean([score(x,r,k) for x in selected[arm]]) for arm in ("KNOWLEDGE","UNIFORM"))
            rev=mean([score(reversed_ast(x),r,k) for x in selected["KNOWLEDGE"]]);s,l=r["returns"]["SHORT"][k],r["returns"]["LONG"][k]
            for arm,x in zip(arms,(a,b,rev,s,l,(s+l)/2,0.)):z[arm].append(x)
    results={};diffs={}
    for c,z in values.items():
        stats={}
        for arm,v in z.items():
            q=[x for x in v if x is not None];stats[arm]={"mean":mean(q),"q05":pct(q,.05),"worst":min(q),"negative_weeks":sum(x<0 for x in q),"complete_weeks":len(q)}
        d=[a-b if a is not None else None for a,b in zip(z["KNOWLEDGE"],z["UNIFORM"])];diffs[c]={"mean":mean([x for x in d if x is not None]),"ci95":ci(d)}
        results[c]=stats
    # Target action L1 geometry only. No claim of actual rebalancing or continuous NAV.
    l1={}
    for arm in selected:
        a=[target_l1([action(x,r["features"]) for r in ev]) for x in selected[arm]]
        avg=mean(a) if all(z is not None for z in a) else None
        l1[arm]={"mean":avg,"valid_sequences":sum(z is not None for z in a),"hypothetical_total_target_change_cost_fraction":{str(c):avg*c/10000 if avg is not None else None for c in COSTS}}
    base["results"]={"weekly_reset_reference":results,"target_L1_diagnostic":l1}
    d=diffs["5"];ok=d["ci95"] is not None and d["mean"]>=.0005 and d["ci95"][0]>0 and diffs["0"]["mean"]>0
    base["primary"]={"contrast":"KNOWLEDGE_MINUS_UNIFORM","all_costs":diffs,"material_fraction_per_week":.0005,"support":bool(ok)}
    base["status"]="HOLD_IDENTICAL_ACTIONS" if same else ("HOLD_INTERVAL" if d["ci95"] is None else ("SUPPORTED_SCOPED_DESCRIPTIVE" if ok else "NOT_SUPPORTED_SCOPED_DESCRIPTIVE"))
    return base
def write_private_panel(panel,path):
    p=pathlib.Path(path);req(p.parent.is_dir() and stat.S_IMODE(p.parent.stat().st_mode)&0o077==0 and not p.exists(),"PRIVATE_DESTINATION")
    raw=canon(panel);validate_panel(panel);fd=os.open(str(p),os.O_WRONLY|os.O_CREAT|os.O_EXCL|getattr(os,"O_NOFOLLOW",0),0o600)
    with os.fdopen(fd,"wb") as f:f.write(raw);f.flush();os.fsync(f.fileno())
    req(stat.S_IMODE(p.stat().st_mode)==0o600 and p.read_bytes()==raw,"PANEL_READBACK")
    return {"status":"PRIVATE_PANEL_CAPTURED","panel_sha256":sha(raw),"panel_bytes":len(raw),"planned_weeks":panel["planned_weeks"],"fixed_members":24,"basket_counts":panel["basket_counts"],"science_main_runs":0,"raw_rows_public":0}
def controls():
    req(len(universe())==72 and len(set(universe()))==72,"CANDIDATE_UNIVERSE")
    g,r=draw(SEEDS[0]);req(len(g)==len(r)==12 and g[:6]==PRIOR and g==draw(SEEDS[0])[0],"BUDGET_REPRO")
    req(action((0,-1),[-1,0,0,0,0,0])=="LONG" and action((0,-1),[1,0,0,0,0,0])=="SHORT","LEVEL_DIRECTION")
    req(action((0,-1,2,-1),[-1,0,1,0,0,0])=="CASH" and action((0,-1,2,-1),[-1,0,-1,0,0,0])=="LONG","AGREEMENT")
    req(action((0,1),[0,0,0,0,0,0])=="CASH" and action((0,1),None) is None,"ZERO_MISSING")
    req(action(reversed_ast((0,-1)),[-1,0,0,0,0,0])=="SHORT","REVERSE")
    req(target_l1(["SHORT","LONG","CASH"])==4 and target_l1(["LONG"]*10)==2 and target_l1(["LONG",None]) is None,"TARGET_L1")
    dev=[{"features":[-1,0,0,0,0,0],"returns":{"SHORT":[-.02]*4,"LONG":[.01]*4}}]
    cache={};req(choose([(0,1),(0,-1)],dev,cache)==(0,-1) and len(cache)==2,"FIXED_SELECT")
    req(choose([(0,1)],dev,{}) is None,"CASH_REJECTION")
    req(ci([0.]*150)==[0.,0.],"BLOCK_ZERO")
    print(json.dumps({"status":"PASS","controls":10,"actual_source_reads":0,"science_main_runs":0}))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--control",action="store_true");p.add_argument("--capture",action="store_true");p.add_argument("--evaluate",action="store_true");p.add_argument("--panel");p.add_argument("--panel-sha256")
    for k in ("contract","holding-module","d1a","calendar","selected","p2013","p2014","p2015","p2016","out"):p.add_argument("--"+k)
    a=p.parse_args()
    try:
        req(sum((a.control,a.capture,a.evaluate))==1,"EXACT_ONE_MODE")
        src=[getattr(a,k) for k in ("contract","holding_module","d1a","calendar","selected","p2013","p2014","p2015","p2016")]
        if a.control:
            req(not any(src) and not a.panel and not a.panel_sha256 and not a.out,"CONTROL_SCOPE");controls()
        elif a.capture:
            req(all(src) and a.out and not a.panel and not a.panel_sha256,"CAPTURE_SCOPE");out=pathlib.Path(a.out);req(out.parent.is_dir() and stat.S_IMODE(out.parent.stat().st_mode)&0o077==0 and not out.exists(),"PRIVATE_DESTINATION");print(json.dumps(write_private_panel(capture(*src),a.out),sort_keys=True))
        else:
            req(a.panel and a.panel_sha256 and not any(src) and not a.out,"EVAL_SCOPE");b=pathlib.Path(a.panel).read_bytes();req(len(b)<=LIMIT and sha(b)==a.panel_sha256,"PANEL_PIN");panel=json.loads(b);req(canon(panel)==b,"PANEL_CANONICAL");print(json.dumps(evaluate(panel),sort_keys=True,indent=2,allow_nan=False))
    except Hold as e:print(json.dumps({"status":"HOLD","reason":str(e)}));sys.exit(2)
    except Exception as e:print(json.dumps({"status":"HOLD_RUNTIME","exception_type":type(e).__name__}));sys.exit(2)
