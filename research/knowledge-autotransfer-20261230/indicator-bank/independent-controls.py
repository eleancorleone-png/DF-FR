# Append after exact reviewed adapter and trusted source/descriptor inputs SOURCES and DESCRIPTOR_RAW.
env,pin=load(SOURCES)
desc=source_descriptors(DESCRIPTOR_RAW); entries=catalog(pin,desc)
checks=0
def check(cond,name):
 global checks
 if not cond: raise AssertionError(name)
 checks+=1
def approx(x,y):
 return x is not None and abs(x-y)<=1e-10
rows=fixture(431,n=75); b=bank(rows,env,entries)
v=[r["base_qty"] for r in rows]; c=[r["close"] for r in rows]; tp=[(r["high"]+r["low"]+r["close"])/3 for r in rows]
for w in (5,10,20):
 ema=c[0]
 for i in range(len(c)):
  if i:ema=2/(w+1)*c[i]+(1-2/(w+1))*ema
  if i<w-1: check(b[f"sma_rel.{w}"][i] is None and b[f"ema_rel.{w}"][i] is None and b[f"rolling_vwap_rel.{w}"][i] is None,"warm")
  else:
   check(approx(b[f"sma_rel.{w}"][i],c[i]/(sum(c[i-w+1:i+1])/w)-1),"SMA")
   check(approx(b[f"ema_rel.{w}"][i],c[i]/ema-1),"EMA")
   check(approx(b[f"rolling_vwap_rel.{w}"][i],c[i]/(sum(v[j]*tp[j] for j in range(i-w+1,i+1))/sum(v[i-w+1:i+1]))-1),"VWAP")
  if i<w:check(b[f"roc.{w}"][i] is None and b[f"hist_vol.{w}"][i] is None,"ROC warm")
  else:
   z=[c[j]/c[j-1]-1 for j in range(i-w+1,i+1)]
   center=sum(z)/w
   check(approx(b[f"hist_vol.{w}"][i],(sum((a-center)**2 for a in z)/w)**.5),"VOL")
   check(approx(b[f"roc.{w}"][i],c[i]/c[i-w]-1),"ROC")
flat=fixture(91,n=33)
for r in flat:r.update(open=100,close=100,high=101,low=99,base_qty=2)
f=bank(flat,env,entries)
for i in range(len(flat)):
 check(f["ta_obv"][i]==2*(i+1),"ta OBV tie")
 if i>=2:check(f["rsi2"][i]==50,"RSI2 flat")
 if i>=14:check(f["ta_rsi14"][i]==100 and f["ta_mfi14"][i] is None,"ta RSI flat100 MFI no-flow")
 if i>=13:check(approx(f["ta_atr_rel"][i],.02),"ATR")
zero=[{**r,"base_qty":0} for r in flat]
z=bank(zero,env,entries)
check(all(x is None for w in (5,10,20) for x in z[f"rolling_vwap_rel.{w}"]),"zero volume")
alt=[dict(r) for r in rows]
for r in alt[55:]:r.update(open=r["open"]*2,close=r["close"]*2,high=r["high"]*2,low=r["low"]*2,base_qty=r["base_qty"]*3)
b2=bank(alt,env,entries)
for k in entries:check(b[k][:55]==b2[k][:55],"future prefix "+k)
for key,val in (("available_ms",0),("close",float("nan")),("base_qty",-1),("open",True)):
 bad=[dict(r) for r in rows];bad[28][key]=val
 try:bank(bad,env,entries)
 except ValueError:check(True,"bad row refused")
 else:raise AssertionError("bad row accepted")
for ast0 in (["gt",term("ta_rsi14"),term("roc.5")],["gt",term("nonexistent"),term("roc.5")],["evil",term("roc.5")]):
 try:validate_expression(ast0,entries,env["ast"]["PRIM"])
 except ValueError:check(True,"typed refusal")
 else:raise AssertionError("bad AST accepted")
signals=[False]*len(rows)
for i in [25,26,28]:signals[i]=True
sp=list(range(25,30)); ret=economics(rows,signals,sp,env["economic"]["step"])
w=1.;previous=False
for i,e in zip(sp,ret["events"]):
 turn=2*int(previous!=signals[i]);gross=(c[i+2]/c[i+1]-1) if signals[i] else 0.
 net=(1-.0025*turn)*(1+gross)-1
 check(approx(e["net"],net) and e["turnover"]==turn,"economics")
 check(rows[i]["available_ms"]<e["decision_ms"]<rows[i+1]["close_ms"]<rows[i+2]["available_ms"],"clock")
 w*=1+net;previous=signals[i]
w*=1-.0025*2*int(previous)
check(approx(ret["wealth"],w),"terminal cost")
print("INDEPENDENT",checks,"all passed")
