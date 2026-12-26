import pathlib,hashlib,importlib.util,contextlib,io,json,sys
from decimal import Decimal as D
from fractions import Fraction as F
P=pathlib.Path;ROOT=P(__file__).resolve().parent;SRC=ROOT/'finite_depth_m10.py';PIN='178f0b9d0192129d1490aeca11f1900ebfcd3a302b9b871c7ef7c827ce1546cd'
def enc(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def norm(x):return format(D(x).normalize(),'f')
def rat(a,b):
 x=F(a)/F(b);return {'numerator':x.numerator,'denominator':x.denominator,'decimal_12dp':format(D(x.numerator)/D(x.denominator),'.12f')}
def load():
 assert hashlib.sha256(SRC.read_bytes()).hexdigest()==PIN;spec=importlib.util.spec_from_file_location('fixed_m10',SRC);m=importlib.util.module_from_spec(spec);buf=io.StringIO()
 with contextlib.redirect_stdout(buf):spec.loader.exec_module(m)
 assert not buf.getvalue() and not hasattr(m,'actual') and not hasattr(m,'specs');return m
def preflight(s,w,q,regime):
 if type(s)is not int or s not in (-1,1) or regime not in ('shallow','deep') or type(w)is not D or type(q)is not D or not w.is_finite() or not q.is_finite() or w<=0 or q<=0 or w.as_tuple().exponent< -8 or q.as_tuple().exponent< -3:return None,'INVALID_FINITE_OR_PRECISION'
 b=D(1004)*q*D('1.001');return b,('BUDGET_EXCEEDED' if b>w else None)
def oracle(s,w,q,regime):
 a,b=(D('.1'),D('.2')) if regime=='shallow' else (D(1),D(2));f1=min(q,a);f2=min(max(q-f1,D(0)),b);filled=f1+f2
 legs=[(f1,D(1000+s))]+([(f2,D(1000+3*s))] if f2 else []);n=sum((qty*px for qty,px in legs),D(0));fee=n*D('.001');spread=filled;depth=f2*2;cost=fee+spread+depth
 return {'fills':[{'qty':norm(qty),'price':norm(px),'fee':norm(qty*px*D('.001')),'liquidity':'TAKER'} for qty,px in legs],'filled':norm(filled),'remaining':norm(q-filled),'terminal':'FILLED' if filled==q else 'CANCELED','wallet':norm(w-fee),'position':norm(s*filled),'notional':norm(n),'fee':norm(fee),'spread':norm(spread),'depth_cost':norm(depth),'total_cost':norm(cost),'fill_rate':rat(filled,q),'fill_notional_to_W':rat(n,w),'total_cost_to_W':rat(cost,w),'cancel_count':int(filled<q),'depth_callbacks':1}
def run(m,s,w,q,regime,mode):
 meta={'side':s,'W':norm(w),'q':norm(q),'depth':regime,'size_mode':mode};bound,reason=preflight(s,w,q,regime)
 if reason:return {'case':meta,'status':'PREFLIGHT_REJECT','reason':reason,'required_upper_bound':norm(bound) if bound is not None else None,'engine_invoked':False,'fee':'0','position':'0','wallet':norm(w),'remaining':norm(q),'terminal':'NOT_SUBMITTED'}
 exp=oracle(s,w,q,regime);sizes=('0.100','0.200') if regime=='shallow' else ('1.000','2.000')
 try:
  r=m.case(s,qs=(format(q,'.3f'),),limit='1004.0' if s>0 else '996.0',wallet=str(w),depth_sizes=sizes);f=r['fills'];filled=sum((D(x['qty']) for x in f),D(0));n=sum((D(x['qty'])*D(x['price']) for x in f),D(0));fee=sum((D(x['fee']) for x in f),D(0));spread=filled;depth=sum((D(x['qty'])*(D(x['price'])-D(1000+s))*s for x in f),D(0));cost=fee+spread+depth;assert len(r['orders'])==1;o=r['orders'][0]
  act={'fills':[{'qty':norm(x['qty']),'price':norm(x['price']),'fee':norm(x['fee']),'liquidity':x['liquidity']} for x in f],'filled':norm(o['filled']),'remaining':norm(o['leaves']),'terminal':o['status'],'wallet':norm(r['wallet']),'position':norm(r['position']),'notional':norm(n),'fee':norm(fee),'spread':norm(spread),'depth_cost':norm(depth),'total_cost':norm(cost),'fill_rate':rat(filled,q),'fill_notional_to_W':rat(n,w),'total_cost_to_W':rat(cost,w),'cancel_count':len(r['cancels']),'depth_callbacks':r['depth_callbacks']}
  ok=act==exp and not r['denied'] and not r['rejects'] and all(x['order']==o['id'] for x in f) and all(x==o['id'] for x in r['cancels']) and filled==D(o['filled']) and not r['second_after_first_terminal'];return {'case':meta,'required_upper_bound':norm(bound),'status':'ENGINE_MATCH' if ok else 'ENGINE_HOLD','engine_invoked':True,'oracle':exp,'actual':act,'denied_count':len(r['denied']),'rejected_count':len(r['rejects'])}
 except Exception as e:return {'case':meta,'status':'ENGINE_HOLD','engine_invoked':True,'error_type':type(e).__name__,'oracle':exp}
def main():
 m=load();rows=[]
 for s in (1,-1):
  for w in map(D,['1000','10000','100000','1000000']):
   for dep in ('shallow','deep'):
    for mode,q in [('ratio',w/D(10000)),('fixed',D('.350'))]:rows.append(run(m,s,w,q,dep,mode))
 controls=[]
 for s in (1,-1):
  for w,q,expect in [(D(100),D('.350'),'PREFLIGHT_REJECT'),(D(1000),D('1.01'),'PREFLIGHT_REJECT'),(D('351.7514'),D('.350'),'ENGINE_MATCH'),(D('351.75139999'),D('.350'),'PREFLIGHT_REJECT')]:
   x=run(m,s,w,q,'shallow','control');x['expected_status']=expect;controls.append(x)
 invalid=[preflight(1,D('NaN'),D('.1'),'shallow'),preflight(1,D(1000),D('Infinity'),'shallow'),preflight(1,D(1000),D('.0001'),'shallow'),preflight(1,D('1000.000000001'),D('.1'),'shallow')];invalid_ok=all(reason=='INVALID_FINITE_OR_PRECISION' for b,reason in invalid)
 inv={};fields=('fills','filled','remaining','terminal','position','notional','fee','spread','depth_cost','total_cost','fill_rate','cancel_count')
 for s in (1,-1):
  for dep in ('shallow','deep'):
   xs=[x for x in rows if x['case']['side']==s and x['case']['depth']==dep and x['case']['size_mode']=='fixed'];inv[str(s)+':'+dep]=len(xs)==4 and all(x['status']=='ENGINE_MATCH' for x in xs) and len({enc({k:x['actual'][k] for k in fields}) for x in xs})==1
 ok=len(rows)==32 and all(x['status']=='ENGINE_MATCH' for x in rows) and all(x['status']==x['expected_status'] for x in controls) and invalid_ok and all(inv.values())
 result={'scope':'SYNTHETIC_M10_CAPACITY_FINITE_DEPTH_ONLY','status':'PASS_SCOPED' if ok else 'HOLD','main_cases':rows,'controls':controls,'precision_unit_controls':{'count':len(invalid),'passed':invalid_ok,'engine_invocations':0},'fixed_q_invariance':inv,'actual_engine_invocations':sum(x['engine_invoked'] for x in rows+controls),'boundaries':['NO_REAL_FUNDS_OR_LIVE_MARKET','WALLET_FEE_ONLY_NOT_REALIZED_PNL','SYNTHETIC_EXPOSURE_NOT_STRATEGY_CAPACITY','NOT_COMPLETE_M10_A_OR_RETURN_CLAIM']};print(enc(result).decode());return 0 if ok else 2
if __name__=='__main__':sys.exit(main())
