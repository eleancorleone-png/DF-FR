# Append after exact seam adapter and independently pinned source inputs SOURCES.

meta,orig=load(SOURCES)
checks=0
def check(q,m):
 global checks
 if not q:raise AssertionError(m)
 checks+=1
def refuses(f,m):
 try:f()
 except (ValueError,KeyError,TypeError):
  check(True,m);return
 raise AssertionError(m)
# Custom nontrivial window: offset prior first differs deliberately from excluded 48-lag observation.
allrows=fixture("flat",50)
allrows[0]["close"]="1000"
p=allrows[1:49]
p[0]["close"]="90";p[-1]["close"]="100";p[-25]["close"]="110"
dec=p[-1]["available_ms"]+20
# Earlier row received late, but still in strict known set.
p[2]["available_ms"]=dec-1
s=make_snapshot(p,SCOPE,dec,meta,orig);m=match(s,p,SCOPE,dec,meta,orig)
check(m["rule_signals"]["lagged_state_hold_cash"] is True and m["rule_signals"]["momentum_24h"] is False,"47 versus 48 and 24 exact")
check(D(p[-1]["close"])>D(p[0]["close"]) and D(p[-1]["close"])<D(allrows[0]["close"]),"counterexample distinction")
check(s["available_ms"]==dec-1 and s["prior_last"]==p[-1]["close_ms"],"max actual availability")
check(s["features"]["L1_SMA12"]["unit"]=="quote_price" and type(s["features"]["L1_prior_47_interval_direction"]["value"]) is bool,"typed result")
check(s["features"]["L1_SMA12"]["value"]=="100","SMA12 custom")
with localcontext() as ctx:
 ctx.prec=40
 check(s["features"]["L1_SMA48"]["value"]==str(sum(D(r["close"]) for r in p)/D(48)),"SMA48 Decimal")
refuses(lambda:make_snapshot(allrows[:49],SCOPE,dec,meta,orig),"strict 48 support")
refuses(lambda:make_snapshot(p,SCOPE,dec-1,meta,orig),"earlier bar at receipt")
refuses(lambda:make_snapshot(p,SCOPE,p[-1]["close_ms"]+HOUR,meta,orig),"stale")
import copy
q=copy.deepcopy(s);q["features"]["L1_SMA12"]["value"]="101";q["identity"]=dig({k:v for k,v in q.items() if k!="identity"})
refuses(lambda:match(q,p,SCOPE,dec,meta,orig),"rehashed tampered feature")
tam=copy.deepcopy(p);tam[8]["available_ms"]=tam[8]["close_ms"]
refuses(lambda:make_snapshot(tam,SCOPE,dec,meta,orig),"equal close and availability")
refuses(lambda:make_snapshot(p,{**SCOPE,"instrument":"OTHER"},dec,meta,orig),"scope mismatch")
check(m["eligible_strategy_count"]==0 and m["real_orders"]==0 and m["native_worker_runs"]==0 and m["execution"]=="NONE","no authority")
print("INDEPENDENT_SEAM",checks,"pass")
