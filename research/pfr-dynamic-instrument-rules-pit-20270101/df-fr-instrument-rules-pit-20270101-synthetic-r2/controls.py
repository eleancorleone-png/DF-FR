import ast,hashlib,json,copy,dataclasses
from datetime import datetime,timezone
from pathlib import Path
import rules as R
A=R.A;U,S=A.existing();F=Path.home()/'df-fr-um-mark-funding-source-20270101-synthetic-r2/controls.py';assert hashlib.sha256(F.read_bytes()).hexdigest()=='18cda8f7cc7c163ee7220f0702eafa9a472319e23fa142fa8d6dedf6d2f989e2'
ns={'U':U,'S':S,'json':json,'hashlib':hashlib};exec(compile(ast.Module(body=[n for n in ast.parse(F.read_text()).body if isinstance(n,ast.FunctionDef) and n.name in ('pair','row')],type_ignores=[]),'fixture','exec'),ns)
pair=ns['pair']();t=1700000003000;um=R.um(U,S,pair,'FIXAUSDT',100,100,'boot','clock');v=R.seal(um,1,None,'boot','clock',110,120);k=v.instrument;checks=0
def ck(x):
 global checks
 assert x;checks+=1
def reject(f):
 try:f()
 except (ValueError,KeyError,TypeError,AttributeError):ck(True)
 else:raise AssertionError('EXPECTED_HOLD')
def mark(v,m,price='100',event=t,w=150):return {'scope':R.SCOPE,'instrument':list(v.instrument),'kind':m['mark_kind'],'boot':'boot','clock':'clock','received':w-10,'witness':w,'event_ms':event,'price':price}
def run(history,policy,mf,**kwargs):
 args=dict(cut=200,event_ms=t,existing_qty='0',target_qty='1',order_type='MARKET',limit_price=None,equity='100');args.update(kwargs);return R.feasibility(history,history[0].instrument,'boot','clock',policy,mf,**args)
pol=R.hypothetical_signed_um(um);mf=mark(v,um);out=run([v],pol,mf);ck(out['notional_quote']=='100' and out['modeled_fee_quote_equivalent']=='1/10' and out['quantity_unit']=='SIGNED_BASE');ck(out['actual_feasibility']=='HOLD_NO_ACCOUNT_RULES_OR_AUTHORITY' and all(x==R.UNKNOWN for x in out['actual'].values()))
ck(run([v],pol,mf,target_qty='-1')['notional_quote']=='100');ck(run([v],pol,mf,existing_qty='0.005',target_qty='0.065')['signed_quantity']=='13/200')
for kw in ({'target_qty':'0.03'},{'target_qty':'3'},{'target_qty':'5'},{'limit_price':'10'},{'order_type':'LIMIT','limit_price':'100.05'},{'order_type':'LIMIT','limit_price':'100','target_qty':'0.01'}):reject(lambda:run([v],pol,mf,**kw))
reject(lambda:run([v],{**pol,'fee_rate':'0'},mf));reject(lambda:run([v],{**pol,'known_at_ns':200},mf));reject(lambda:run([v],pol,{**mf,'witness':200}));reject(lambda:run([v],pol,{**mf,'event_ms':t+1}));reject(lambda:run([v],pol,{**mf,'kind':'OKX_MARK'}));reject(lambda:run([v],pol,{**mf,'boot':'next'}));reject(lambda:run([v],pol,mf,cut=R.MARK_AGE+151))
old=copy.deepcopy(um);new=copy.deepcopy(um);new['market_qty']=['1','100','1'];v2=R.seal(new,2,v.version_id,'boot','clock',210,220);ck(v2.rule_id!=v.rule_id and v2.version_id!=v.version_id)
ck(run([v,v2],pol,mf)['version_id']==v.version_id);reject(lambda:run([v,v2],pol,mark(v2,new,w=240),cut=250,target_qty='0.5'))
ck(run([v,v2],pol,mark(v2,new,w=240),cut=250)['version_id']==v2.version_id)
future=R.seal(new,2,v.version_id,'boot','clock',130,140,t+3000);ck(run([v,future],pol,mf)['version_id']==v.version_id);ck(run([v,future],pol,mark(v2,new,event=t+3000),event_ms=t+3000)['version_id']==future.version_id)
reject(lambda:R.asof([v,dataclasses.replace(v2,prev='wrong')],k,'boot','clock',250,t));reject(lambda:R.asof([v2],k,'boot','clock',250,t));reject(lambda:R.asof([v],k,'boot','clock',R.META_AGE+121,t));reject(lambda:R.asof([v],k,'other','clock',200,t))
halted=copy.deepcopy(um);halted['status']='HALT';vh=R.seal(halted,2,v.version_id,'boot','clock',130,140);reject(lambda:run([v,vh],pol,mf))
raw={'instId':'FIX-USD-SWAP','instType':'SWAP','instFamily':'FIX-USD','ctType':'inverse','ctVal':'10','ctValCcy':'USD','ctMult':'1','settleCcy':'FIX','listTime':str(t-10000),'expTime':'','state':'live','lever':'20','tickSz':'0.1','lotSz':'1','minSz':'1','maxLmtSz':'100','maxMktSz':'50'}
inv=R.okx(raw);vi=R.seal(inv,1,None,'boot','clock',110,120);mi=mark(vi,inv)
def paper(m):return {'scope':R.SCOPE,'instrument':list(R.key(m)),'basis':'HYPOTHETICAL_PREDECLARED_NOT_VENUE_FACT','known_at_ns':10,'margin_mode':'ISOLATED_MODEL_ONLY','equity_unit':m['settlement'],'tier_unit':'CONTRACTS','fee_rate':'0.001','risk_cap':'2','model_leverage_cap':'3','tiers':[{'floor':'0','cap':'10','im':'0.5','mm':'0.1','max_leverage':'2'},{'floor':'10','cap':'100','im':'1','mm':'0.2','max_leverage':'1'}]}
pi=paper(inv);z=run([vi],pi,mi,target_qty='5',equity='1');ck(z['notional_quote']=='50' and z['quantity_unit']=='SIGNED_CONTRACTS' and z['settlement_kind']=='INVERSE_BASE' and z['modeled_fee_quote_equivalent']=='1/20')
ck(run([vi],pi,mark(vi,inv,price='200'),target_qty='5',equity='1')['notional_quote']=='50');reject(lambda:run([vi],pi,mi,target_qty='11',equity='1'));reject(lambda:run([vi],{**pi,'tier_unit':'USD'},mi));reject(lambda:run([vi],pi,mi,target_qty='51',equity='10'));reject(lambda:run([vi],pi,mf));reject(lambda:run([vi],pol,mi))
linear={**raw,'instId':'FIX-USDT-SWAP','instFamily':'FIX-USDT','ctType':'linear','ctVal':'0.1','ctValCcy':'FIX','settleCcy':'USDT'};lm=R.okx(linear);vl=R.seal(lm,1,None,'boot','clock',110,120);lp=paper(lm);ml=mark(vl,lm);ck(run([vl],lp,ml,target_qty='5')['notional_quote']=='50');ck(run([vl],lp,mark(vl,lm,price='200'),target_qty='5')['notional_quote']=='100');reject(lambda:run([vl],pi,ml));reject(lambda:R.asof([vi,vl],vi.instrument,'boot','clock',200,t))
for changes in ({'ctMult':'2'},{'ctValCcy':'USD'},{'settleCcy':'FIX'},{'lever':''},{'instType':'OPTION'},{'maxMktSz':''},{'minSz':''},{'expTime':str(t+1000)}):reject(lambda:R.okx({**linear,**changes}))
expiry=t+1000;ymd=datetime.fromtimestamp(expiry/1000,timezone.utc).strftime('%y%m%d')
for suffix in ('TEST','991231','SWAP'):
 reject(lambda:R.okx({**linear,'instType':'FUTURES','instId':'FIX-USDT-'+suffix,'expTime':str(expiry)}))
deliv=R.okx({**linear,'instType':'FUTURES','instId':'FIX-USDT-'+ymd,'expTime':str(expiry)});vd=R.seal(deliv,1,None,'boot','clock',110,120);ck(deliv['funding_kind']=='DELIVERY_NOT_PERPETUAL_FUNDING');reject(lambda:R.asof([vd],vd.instrument,'boot','clock',200,t+1000))
reject(lambda:R.seal({**um,'actual':{}},1,None,'boot','clock',110,120));reject(lambda:R.seal(um,1,None,'boot','clock',90,120));reject(lambda:R.okx({k:v for k,v in raw.items() if k!='lotSz'}))
same=R.seal(um,2,v.version_id,'boot','clock',130,140);ck(same.rule_id==v.rule_id and same.version_id!=v.version_id);ck(run([v,same],pol,mf)['version_id']==same.version_id)
reject(lambda:R.asof([v,same],k,'boot','clock',R.META_AGE+141,t));reject(lambda:R.asof([v,same,same],k,'boot','clock',200,t))
# Recent local witnesses are insufficient if the venue label is stale.
for gap in (0,3000):ck(run([v],pol,mark(v,um,event=t+10000-gap),event_ms=t+10000)['status']=='PAPER_RULE_FEASIBILITY_ONLY')
reject(lambda:run([v],pol,mark(v,um,event=t+10000-3001),event_ms=t+10000));reject(lambda:run([v],pol,mark(v,um,event=t),event_ms=t+60000))
for gap in (0,10000):ck(run([vi],pi,mark(vi,inv,event=t+20000-gap),event_ms=t+20000,equity='1')['status']=='PAPER_RULE_FEASIBILITY_ONLY')
reject(lambda:run([vi],pi,mark(vi,inv,event=t+20000-10001),event_ms=t+20000,equity='1'));reject(lambda:run([vi],pi,mark(vi,inv,event=t),event_ms=t+60000,equity='1'))
print(json.dumps({'status':'PASS_SYNTHETIC_RULES_PIT_FEASIBILITY_ONLY','checks':checks,'actual_requests':0,'actual_source_reads':0,'account_calls':0,'actual_rules_admitted':False,'real_orders':0,'formal_qualification':'NOT_EVALUATED'},sort_keys=True))
