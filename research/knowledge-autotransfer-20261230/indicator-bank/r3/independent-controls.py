# Append after exact R3 adapter, trusted source input SOURCES, DESCRIPTOR_RAW, and RESULT=run(...).

env,pin=load(SOURCES); entries=catalog(pin,source_descriptors(DESCRIPTOR_RAW))
checks=0
def check(x,label):
 global checks
 if not x: raise AssertionError(label)
 checks+=1
def near(x,y):
 return x is not None and abs(x-y)<1e-9
rows=fixture(531,n=79)
b=bank(rows,env,entries)
h=[r["high"] for r in rows]; l=[r["low"] for r in rows]; c=[r["close"] for r in rows]; v=[r["base_qty"] for r in rows]
tp=[(H+L+C)/3 for H,L,C in zip(h,l,c)]
K=[None]*len(rows)
# Wilder recurrence on physically aligned days: first DM/TR day1, initial first 14 positive-move sums through day14.
tr=[]; pos=[]; neg=[]
for i in range(1,len(rows)):
 tr.append(max(h[i]-l[i],abs(h[i]-c[i-1]),abs(l[i]-c[i-1])))
 up=h[i]-h[i-1]; dn=l[i-1]-l[i]
 pos.append(up if up>dn and up>0 else 0)
 neg.append(dn if dn>up and dn>0 else 0)
DX=[None]*len(rows); t,p,n=[sum(x[:14]) for x in (tr,pos,neg)]
ADX=[None]*len(rows)
for i in range(14,len(rows)):
 if i>14:
  t=t-t/14+tr[i-1];p=p-p/14+pos[i-1];n=n-n/14+neg[i-1]
 DX[i]=100*abs(p-n)/(p+n) if t>0 and p+n>0 else 0.
 if i==27: ADX[i]=sum(DX[14:28])/14
 if i>27: ADX[i]=(13*ADX[i-1]+DX[i])/14
for i in range(len(rows)):
 if i>=13:
  mn=min(l[i-13:i+1]);mx=max(h[i-13:i+1])
  K[i]=100*(c[i]-mn)/(mx-mn)
  check(near(b["ta_stoch_k14"][i],K[i]),"K")
 else: check(b["ta_stoch_k14"][i] is None,"K warmup")
 if i>=15: check(near(b["ta_stoch_d14_3"][i],sum(K[i-2:i+1])/3),"D")
 else:check(b["ta_stoch_d14_3"][i] is None,"D warmup")
 if i>=25:
  H=h[i-25:i+1];L=l[i-25:i+1]
  check(near(b["ta_aroon_up25"][i],4*H.index(max(H))),"Aroon Up earliest tie")
  check(near(b["ta_aroon_down25"][i],4*L.index(min(L))),"Aroon Down earliest tie")
 else: check(b["ta_aroon_up25"][i] is None and b["ta_aroon_down25"][i] is None,"Aroon warmup")
 if i>=19:
  pp=tp[i-19:i+1];m=sum(pp)/20;mad=sum(abs(x-m) for x in pp)/20
  check(near(b["ta_cci20"][i],(tp[i]-m)/(.015*mad)),"CCI")
  money=sum(((2*c[j]-h[j]-l[j])/(h[j]-l[j]) if h[j]!=l[j] else 0)*v[j] for j in range(i-19,i+1))
  check(near(b["ta_cmf20"][i],money/sum(v[i-19:i+1])),"CMF")
 else:check(b["ta_cci20"][i] is None and b["ta_cmf20"][i] is None,"CCI CMF warm")
 if i>=20:
  # Original source treats unchanged close as positive, rather than true aggressor flow.
  g=sum((1 if c[j]>=c[j-1] else -1)*v[j] for j in range(i-19,i+1))
  check(near(b["ta_obv_delta_fraction20"][i],g/sum(v[i-19:i+1])),"OBV fraction")
 else:check(b["ta_obv_delta_fraction20"][i] is None,"OBV warmup")
 if i>=27:check(near(b["ta_adx14"][i],ADX[i]),"ADX aligned")
 else:check(b["ta_adx14"][i] is None,"ADX warmup")
flat=[dict(r,open=100,close=100,high=100,low=100,base_qty=0) for r in rows]
f=bank(flat,env,entries)
for name in ("ta_cci20","ta_cmf20","ta_stoch_k14","ta_stoch_d14_3","ta_obv_delta_fraction20"):
 check(all(x is None for x in f[name]),"zero denominator "+name)
check(f["ta_adx14"][26] is None and f["ta_adx14"][27]==0,"flat ADX")
check(f["ta_aroon_up25"][25]==0 and f["ta_aroon_down25"][25]==0,"earliest equal Aroon")
for r in flat:r["base_qty"]=7
f=bank(flat,env,entries);check(f["ta_cmf20"][19]==0 and f["ta_obv_delta_fraction20"][20]==1,"CMF flat / OBV tie")
rising=[dict(r,open=100+i,close=100+i,high=101+i,low=99+i,base_qty=2) for i,r in enumerate(rows)]
g=bank(rising,env,entries);check(all(near(x,100) for x in g["ta_adx14"][27:]),"rising ADX")
alt=[dict(r) for r in rows]
for r in alt[51:]:r.update(open=r["open"]*2,close=r["close"]*2,high=r["high"]*2,low=r["low"]*2,base_qty=r["base_qty"]*3)
a=bank(alt,env,entries)
for key in b:check(a[key][:51]==b[key][:51],"future suffix "+key)
pr=env["ast"]["PRIM"]
check(sum(x["kind"]=="constant" for x in entries.values())==11 and sum(x["kind"]=="indicator" for x in entries.values())==33,"constant separation")
for op,key,threshold in [("gt","ta_adx14","threshold.rsi30"),("gt","ta_cmf20","threshold.obv_frac0"),("gt","ta_cci20","threshold.stoch20"),("sub","ta_aroon_up25","threshold.rsi30")]:
 try:validate_expression([op,term(key),term(threshold)],entries,pr)
 except ValueError:check(True,"typed refusal")
 else:raise AssertionError("cross unit accepted")
check(validate_expression(["gt",term("ta_adx14"),term("threshold.adx25")],entries,pr)[0]=="b","typed good")
for scene in RESULT["scenes"]:
 rr=fixture(scene["seed"]); w=1.; prev=False; q=scene["candidates"][0]["metrics"]
 for e in q["events"]:
  i=e["signal"]; position=e["position"]; turn=2*int(prev!=position);gross=(rr[i+2]["close"]/rr[i+1]["close"]-1) if position else 0.
  net=(1-.0025*turn)*(1+gross)-1;w*=1+net;prev=position
  check(near(net,e["net"]) and turn==e["turnover"],"cost path")
  check(rr[i]["available_ms"]<e["decision_ms"]<rr[i+1]["close_ms"]<rr[i+2]["available_ms"],"clock")
 w*=1-.0025*2*int(prev)
 check(near(w,q["wealth"]),"terminal exit")
print("INDEPENDENT_R3",checks,"all passed")
