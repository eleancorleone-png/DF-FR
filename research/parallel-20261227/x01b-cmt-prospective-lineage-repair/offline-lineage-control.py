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
d=x.START;c=db()
for i in range(22):
    if attempt(c,d,1,[(d,(f"{1+i/100:.2f}",f"{2+i/100:.2f}",f"{3+i/100:.2f}"))])!="OBSERVED":raise AssertionError("INPUT")
    d=x.nextday(d)
stamp=x.slot(x.END,2)+dt.timedelta(hours=1)
out=x.score(c,stamp)
check("VALID_RAW_LINEAGE",out["observation_raw_bindings_verified"]==22 and out["forecast_lineages_verified"]==2)
r=c.execute("select * from forecast order by target").fetchone()
p=x.json.loads(r["payload"])
check("MATURE_EXACT_20",len(p["lineage"])==20 and p["lineage"][0]["current"]["day"]==r["origin"] and p["lineage_sha256"]==x.sha(x.canon(p["lineage"]).encode()))
image=c.serialize()
def fresh():
    z=db();z.deserialize(image);z.row_factory=sqlite3.Row;return z
def bad(name,statement,args=()):
    z=fresh()
    with z:z.execute(statement,args)
    reject(name,lambda:x.score(z,stamp))
bad("BAD_OBSERVATION_VALUE","update observation set a='999' where day=?",(str(x.START),))
bad("WRONG_RAW_REFERENCE","update observation set raw_sha=? where day=?",("0"*64,str(x.START)))
bad("WRONG_OBSERVED_TIME","update observation set observed=? where day=?", (x.slot(x.START,1).isoformat(),str(x.START)))
bad("MISSING_OBSERVATION","delete from observation where day=?",(str(x.START),))
fake=body([(x.START,("9","9","9"))])
bad("REHASHED_RAW_NOT_LOCKED","update attempt set raw=?,raw_sha=? where day=?",(fake,x.sha(fake),str(x.START)))
bad("WRONG_ATTEMPT_WINDOW","update attempt set end=? where day=?",(x.slot(x.START,1).isoformat(),str(x.START)))
for name,edit in [("LINEAGE_OMITTED",lambda q:q["lineage"].pop()),("LINEAGE_FALSE_VALUE",lambda q:q["lineage"][0]["current"]["bp"].__setitem__(0,"999")),("FALSE_PREDICTOR",lambda q:q.__setitem__("F","999")),("IMMATURE_INPUT",lambda q:q["lineage"][0]["current"].__setitem__("observed_utc","2027-06-01T07:00:00+00:00"))]:
    q=x.json.loads(r["payload"]);edit(q);q["lineage_sha256"]=x.sha(x.canon(q["lineage"]).encode());payload=x.canon(q)
    bad(name,"update forecast set payload=?,digest=? where target=?",(payload,x.sha(payload.encode()),r["target"]))
bad("LATE_COMMIT","update forecast set commit_seen=? where target=?",(x.cutoff(x.date(r["target"])).isoformat(),r["target"]))
z=fresh()
with z:z.execute("update forecast set commit_seen=NULL where target=?",(r["target"],))
check("UNACK_EXCLUDED",x.score(z,stamp)["unacknowledged_excluded"]==1)
z=fresh();check("REVISION_DOES_NOT_REWRITE",attempt(z,d,1,[(x.date(r["origin"]),("9","9","9")),(d,("1","2","3"))])=="OBSERVED" and x.score(z,stamp)["revision_count"]==1)
# Fallback receipt must be verified independently.
z=db();d=x.START;attempt(z,d,1,[]);attempt(z,d,2,[(d,("1","2","3"))])
check("FALLBACK_RAW_VALID",x.audit_observations(z)==1)
with z:z.execute("update attempt set raw=?,raw_sha=? where day=? and slot=1",(fake,x.sha(fake),str(d)))
reject("FALLBACK_NOT_MISSING",lambda:x.score(z,stamp))
print(x.canon({"status":"PASS_OFFLINE_LINEAGE_CONTROLS","checks":done,"n":len(done),"actual_get_attempts":0,"full_previous_controls":"NOT_RERUN","disk_reopen":"NOT_RUN"}))
