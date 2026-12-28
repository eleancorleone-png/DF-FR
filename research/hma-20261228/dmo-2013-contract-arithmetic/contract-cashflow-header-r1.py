"""Fixed historical D1A contractual arithmetic; private input only, no networking."""
import argparse, collections, datetime as dt, decimal as de, hashlib, json, pathlib, re, sys
D=de.Decimal
de.getcontext().prec=36
COB=dt.date(2013,1,2)
SETTLE=dt.date(2013,1,3)
D1_SHA="b8c5e51912124758a82e98ad42e3fc9f0a5bea84cd6fdfed490d2e59ab3fad8a"
PX_SHA="39d74ea51de60e1279fe47c30470b2e39dd9152d5e2cc1d4e7aa192e72f0eb58"
Q6=D("0.000001"); Q2=D("0.01"); TOL=Q6
FRAC={"½":(1,2),"¼":(1,4),"¾":(3,4),"⅛":(1,8),"⅜":(3,8),"⅝":(5,8),"⅞":(7,8)}
MON={s:i+1 for i,s in enumerate(("jan","feb","mar","apr","may","jun","jul","aug","sep","oct","nov","dec"))}
class Hold(Exception): pass
def req(test, code):
    if not test: raise Hold(code)
def quant(x,q=Q6): return x.quantize(q,rounding=de.ROUND_HALF_UP)
def accrued(coupon,past,following,settle,ex):
    req(past<=settle<following and past<=ex<following,"date_order")
    t=(settle-past).days; s=(following-past).days
    return quant(coupon/D(2)*(D(t)/D(s)-(1 if settle>ex else 0)))
def coupon_name(value, maturity):
    if not isinstance(value,str): return None
    value=" ".join(value.split())
    m=re.fullmatch(r"(\d+(?:\.\d+)?|\d*\s*[½¼¾⅛⅜⅝⅞]|\d+\s+\d+/\d+|\d+/\d+)\s*%\s+Treasury (?:Gilt|Stock)\s+(\d{4})",value,re.I)
    if not m or int(m[2])!=maturity.year: return None
    x=m[1].strip()
    if x[-1] in FRAC:
        a,b=FRAC[x[-1]]; v=D(x[:-1].strip() or 0)+D(a)/D(b)
    elif "/" in x:
        p=x.split(); a,b=map(int,p[-1].split("/"))
        if b not in (2,4,8,16) or not 0<a<b: return None
        v=D(int(p[0]) if len(p)==2 else 0)+D(a)/D(b)
    else: v=D(x)
    return v if D(0)<v<D(100) else None
def dividend_days(value):
    if not isinstance(value,str): return None
    s=" ".join(value.lower().split())
    m=re.fullmatch(r"(\d{1,2})\s+([a-z]{3})\s*/\s*(?:(\d{1,2})\s+)?([a-z]{3})",s)
    if not m or m[2] not in MON or m[4] not in MON: return None
    d1=int(m[1]); d2=int(m[3] or m[1]); a,b=MON[m[2]],MON[m[4]]
    if (b-a)%12!=6: return None
    try:
        dt.date(2013,a,d1);dt.date(2013,b,d2)
    except ValueError: return None
    return {(a,d1),(b,d2)}
def controls():
    c=D("1.75");a=accrued(c,dt.date(2013,3,7),dt.date(2013,9,7),dt.date(2013,4,10),dt.date(2013,8,28))
    req(a==D(".161685"),"official_reopening")
    issue=dt.date(2013,2,15); prev=dt.date(2013,1,22); nxt=dt.date(2013,7,22)
    req(quant(D(".625")*D((nxt-issue).days)/D((nxt-prev).days))==D(".542127"),"official_short_first")
    req(coupon_name("3½% War Loan",dt.date(2015,3,9)) is None,"official_war_loan_rejected")
    req(coupon_name("1¾% Treasury Gilt 2022",dt.date(2022,9,7))==D("1.75"),"coupon")
    req(dividend_days("7 Mar/Sep")=={(3,7),(9,7)},"dividend")
    req(dividend_days("7 Mar/8 Sep")=={(3,7),(9,8)},"distinct_day")
    req(dividend_days("7 Mar/Dec") is None,"invalid_cycle")
    p,n,e=dt.date(2012,7,7),dt.date(2013,1,7),dt.date(2013,1,1)
    req(accrued(D(4),p,n,e,e)>0 and accrued(D(4),p,n,dt.date(2013,1,2),e)<0,"ex_sign")
    req(accrued(D(4),p,n,p,e)==0,"zero_coupon_date")
    print(json.dumps({"controls":9,"raw_reads":0,"real_gets":0,"status":"PASS"}))
def private_run(d1a, price):
    import xlrd
    def read(path,expected,expected_size=None):
        b=pathlib.Path(path).read_bytes()
        req(hashlib.sha256(b).hexdigest()==expected,"source_hash")
        req(expected_size is None or len(b)==expected_size,"source_size")
        return xlrd.open_workbook(file_contents=b,on_demand=True,ignore_workbook_corruption=False)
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
    b=read(d1a,D1_SHA,32768);s=b.sheet_by_index(0)
    req(b.nsheets==1 and (s.nrows,s.ncols)==(97,9) and s.cell_value(0,2).strip()=="GILTS IN ISSUE ON 02 JANUARY 2013","d1a_structure")
    headings=[(8,"Conventional Gilts"),(53,"Index-linked Gilts (3-month Indexation Lag)"),(70,"Index-linked Gilts (8-month Indexation Lag)"),(79,'Undated Gilts (non "rump")'),(83,'"Rump" Gilts')]
    req(all(" ".join(s.cell_value(i,0).split())==k and s.cell_value(i,1).strip()=="ISIN Code" for i,k in headings),"d1a_classification")
    ids={};all_ids=set()
    for j,(start,_) in enumerate(headings):
        end=headings[j+1][0] if j+1<len(headings) else s.nrows
        for row in range(start+1,end):
            x=ident(s.cell(row,1))
            if x is None:continue
            req(x not in all_ids,"duplicate_d1a");all_ids.add(x)
            if j==0:ids[x]=row
    req(len(ids)==38 and len(all_ids)==69,"d1a_counts")
    bp=read(price,PX_SHA);sp=bp.sheet_by_index(0)
    hd=["Gilt Name","ISIN Code","Redemption Date","Close of Business Date","Clean Price (£)","Dirty Price (£)","Accrued Interest (£)","Yield (%)","Modified Duration"]
    col=[0,1,2,3,4,5,6,7,8]
    req(all(" ".join(str(sp.cell_value(4,i)).split())==v for i,v in zip(col,hd)),"price_header")
    px={}
    for i in range(5,sp.nrows-3):
        if dat(sp.cell(i,3),bp)!=COB:continue
        x=ident(sp.cell(i,1))
        if x:
            req(x not in px,"duplicate_price");px[x]=i
    req(len(px)==241 and all_ids<=set(px),"price_identity_coverage")
    rejects=collections.Counter();branches=collections.Counter();n=0;err=[[],[],[]];passes=[0,0,0];clean2=0
    for x,r in ids.items():
        pr=px[x]
        maturity=dat(s.cell(r,2),b);issue=dat(s.cell(r,3),b);ex=dat(s.cell(r,5),b)
        if maturity is None or issue is None or ex is None or not issue<=COB<SETTLE<maturity or dat(sp.cell(pr,2),bp)!=maturity:
            rejects["contract_dates_or_maturity_mismatch"]+=1;continue
        coupon=coupon_name(s.cell_value(r,0),maturity)
        if coupon is None:
            rejects["issuer_coupon_name_unsupported"]+=1;continue
        days=dividend_days(s.cell_value(r,4))
        if days is None or (maturity.month,maturity.day) not in days:
            rejects["dividend_cycle_unsupported"]+=1;continue
        sched=sorted(dt.date(y,m,d) for y in (2012,2013,2014) for m,d in days)
        past=max(q for q in sched if q<=SETTLE);following=min(q for q in sched if q>SETTLE)
        if (past-issue).days<366:
            rejects["first_coupon_regular_not_established"]+=1;continue
        if not past<=ex<following or ex.weekday()>=5 or not 1<=(following-ex).days<=20:
            rejects["observed_ex_date_not_bound_to_period"]+=1;continue
        a,b_dirty,c=(number(sp.cell(pr,i)) for i in (4,5,6))
        if any(v is None for v in (a,b_dirty,c)) or a<=0 or b_dirty<=0:
            rejects["price_cells_unsupported"]+=1;continue
        predicted=accrued(coupon,past,following,SETTLE,ex)
        e=(abs(predicted-c),abs(quant(a+c)-b_dirty),abs(quant(a+predicted)-b_dirty))
        n+=1;clean2+=int(abs(a-quant(a,Q2))<=TOL);branches["ex" if SETTLE>ex else "cum"]+=1
        for j,v in enumerate(e):
            err[j].append(v);passes[j]+=int(v<=TOL)
    req(n+sum(rejects.values())==38,"partition")
    names=("accrued_vs_published","published_clean_plus_accrued_vs_dirty","model_clean_plus_accrued_vs_dirty")
    results={k:{"n":n,"pass":passes[j],"fail":n-passes[j],"max_abs_error":str(max(err[j])) if n else None} for j,k in enumerate(names)}
    out={"status":"PASS_SCOPED_CONTRACT_ARITHMETIC" if n>0 and all(k==n for k in passes) and clean2==n else "HOLD_CONTRACT_ARITHMETIC_OR_COVERAGE","cohort_conventional":38,"all_d1a":69,"all_reference":241,"outside_d1a_reference":172,"nonconventional_d1a_excluded":31,"admitted":n,"exclusions":dict(rejects),"cum_ex":dict(branches),"clean_two_decimals_pass":clean2,"checks":results,"source_sha256":{"d1a":D1_SHA,"reference":PX_SHA},"reference_cob":COB.isoformat(),"reference_settlement":SETTLE.isoformat(),"tolerance_gbp_per100":str(TOL),"raw_rows_output":0,"new_source_gets":0,"real_orders":0,"esa":False}
    b.release_resources();bp.release_resources()
    print(json.dumps(out,sort_keys=True,indent=2))
def main():
    p=argparse.ArgumentParser();p.add_argument("--control",action="store_true");p.add_argument("--d1a");p.add_argument("--price")
    a=p.parse_args()
    try:
        if a.control:
            req(not a.d1a and not a.price,"control_no_inputs");controls()
        else:
            req(a.d1a and a.price,"two_private_inputs");private_run(a.d1a,a.price)
    except Hold as e:print(json.dumps({"status":"HOLD","reason":str(e)}));sys.exit(2)
    except Exception as e:print(json.dumps({"status":"HOLD_RUNTIME","exception_type":type(e).__name__}));sys.exit(2)
if __name__=="__main__":main()
