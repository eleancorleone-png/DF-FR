import sys, types, sqlite3, datetime as dt
mod=types.ModuleType("cmt_curve");sys.modules["cmt_curve"]=mod;mod.__file__="cmt_curve.py"
exec(compile(PARSER,"cmt_curve.py","exec"),mod.__dict__)
x=types.ModuleType("x01b");exec(compile(SOURCE,"prospective.py","exec"),x.__dict__)
def body(entries):
    return ('<feed xmlns="http://www.w3.org/2005/Atom" xmlns:d="http://schemas.microsoft.com/ado/2007/08/dataservices" xmlns:m="http://schemas.microsoft.com/ado/2007/08/dataservices/metadata">'+''.join('<entry><content><m:properties><d:NEW_DATE>'+str(d)+'T00:00:00</d:NEW_DATE>'+''.join(f'<d:{k}>{v}</d:{k}>' for k,v in zip(mod.FIELDS,vs))+'</m:properties></content></entry>' for d,vs in entries)+'</feed>').encode()
done=[]
def check(name,v):
    assert v,name;done.append(name)
def reject(name,f):
    try:f()
    except x.Hold:done.append(name)
    else:raise AssertionError(name)
def db():return x.init(sqlite3.connect(":memory:"))
def attempt(c,d,s,entries,late=False,meta=None):
    t=x.slot(d,s);x.claim(c,d,s,t)
    return x.finish(c,d,s,t+dt.timedelta(minutes=31 if late else 1),body(entries) if entries is not None else None,meta or {"http_status":200})
d=x.START; c=db()
reject("EARLY_SLOT",lambda:x.claim(c,d,1,x.slot(d,1)-dt.timedelta(seconds=1)))
reject("FALLBACK_WITHOUT_PRIMARY",lambda:x.claim(c,d,2,x.slot(d,2)))
check("HOLIDAY_MISSING",attempt(c,d,1,[])=="MISSING")
check("FALLBACK_OBSERVED",attempt(c,d,2,[(d,("1","2","3"))])=="OBSERVED")
reject("DUPLICATE_SLOT",lambda:x.claim(c,d,2,x.slot(d,2)))
d=x.nextday(d)
check("REVISION_LOCKED",attempt(c,d,1,[(x.START,("9","9","9")),(d,("1","2","3"))])=="OBSERVED" and x.obs(c,x.START)==(100,200,300) and c.execute("select count(*) from revision").fetchone()[0]==1)
d=x.nextday(d)
check("FUTURE_ROW_REJECTED",attempt(c,d,1,[(d,("1","2","3")),(x.nextday(d),("1","2",""))])=="SCHEMA_HOLD")
reject("SCHEMA_NO_FALLBACK",lambda:x.claim(c,d,2,x.slot(d,2)))
d=x.nextday(d)
check("LATE_RECEIPT",attempt(c,d,1,[(d,("1","2","3"))],True)=="LATE" and x.obs(c,d) is None)
d=x.nextday(d)
check("HTTP_ERROR",attempt(c,d,1,None,meta={"http_status":429})=="ERROR")
reject("HTTP_NO_FALLBACK",lambda:x.claim(c,d,2,x.slot(d,2)))
d=x.nextday(d);check("WEEKEND_SKIP",d.weekday()==0)
check("GAP_NO_BRIDGE",attempt(c,d,1,[(d,("1","2","3"))])=="OBSERVED" and x.change(c,d) is None)
d=dt.date(2027,2,1)
check("MONTH_SCOPE",attempt(c,d,1,[(dt.date(2027,1,29),("1","2","3"))])=="SCHEMA_HOLD")
c=db();d=x.START
for i in range(21):
    check("warmup_"+str(i),attempt(c,d,1,[(d,(f"{1+i/100:.2f}",f"{2+i/100:.2f}",f"{3+i/100:.2f}"))])=="OBSERVED")
    d=x.nextday(d)
check("FIRST_FORECAST",c.execute("select count(*) from forecast").fetchone()[0]==1)
r=c.execute("select * from forecast").fetchone();check("ACK",r["commit_seen"] is not None and r["target"]==str(d))
buf=c.serialize();c.close();c=db();c.deserialize(buf);c.row_factory=sqlite3.Row
check("MEMORY_REOPEN",c.execute("select digest from forecast").fetchone()[0]==r["digest"])
check("NEXT_TARGET",attempt(c,d,1,[(d,("1","2","3"))])=="OBSERVED")
origin=d;d=x.nextday(d)
with c:check("MISSED_FREEZE",x.lock(c,origin,x.cutoff(d)) is False)
check("DST",x.cutoff(dt.date(2027,1,5)).hour==17 and x.cutoff(dt.date(2027,4,5)).hour==16)
reject("SCORE_EARLY",lambda:x.score(c,x.slot(x.END,2)))
check("INSUFFICIENT_SCORE",x.score(c,x.slot(x.END,2)+dt.timedelta(hours=1))["status"]=="HOLD_INSUFFICIENT_COVERAGE")
c=db();d=x.START;i=0
while d<=x.END:
    if attempt(c,d,1,[(d,(f"{1+(i%9)/100:.2f}",f"{2+(i%7)/100:.2f}",f"{3+(i%5)/100:.2f}"))])!="OBSERVED":raise AssertionError("FULL_PANEL")
    d=x.nextday(d);i+=1
out=x.score(c,x.slot(x.END,2)+dt.timedelta(hours=1))
check("FULL_SYNTHETIC_SCORE",out["common_n"]==85 and len(out["week_ci"])==2 and len(out["two_week_sensitivity"])==2)
check("NO_PRIVATE_FORECAST_IN_SCORE",not any(k in out for k in ("forecast","payload","raw")))
print(x.canon({"status":"PASS_OFFLINE_SYNTHETIC_CONTROLS","checks":done,"n":len(done),"actual_get_attempts":0,"disk_reopen":"NOT_RUN","native_scheduler":"NOT_RUN"}))
