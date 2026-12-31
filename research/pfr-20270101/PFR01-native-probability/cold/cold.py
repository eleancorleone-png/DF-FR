import sys,math,json,copy,time,hashlib,subprocess
from pathlib import Path
D=Path(__file__).parent;A=Path.home()/'df-fr-pfr01-native-probability-20270101'
sys.path.insert(0,str(A));import bridge,policy
n=0
def ck(x):
 global n
 assert x;n+=1
def reject(f):
 try:f()
 except ValueError:ck(True)
 else:raise AssertionError('EXPECTED_HOLD')
for file,h in {'policy.py':'885e925d244814abe828457002a8ad8816d3b215b1d79a812d3b843d2ee72b2f','bridge.py':'5705eb034ebad9faf88e0838b7ef1aeb99cf8c05800ddd75918d7a466b3765aa','controls.py':'eb4ecbb6f1e456ad21758091b8f268653c130f29df29a13d4c1ab38e0cf43b3d','technical.json':'8868b5210960efeb78db6e6c22cc0ca72271a89e44c36678f24de8a2b9b091fd'}.items():ck(hashlib.sha256((A/file).read_bytes()).hexdigest()==h)
m=bridge.build();base=bridge.build(control=True);step=m.env['economic']['step']
def close(a,b):return math.isclose(a,b,rel_tol=1e-12,abs_tol=1e-12)
def expect(rows,w,fee):
 if len(rows)<12:return None
 def est(xs):
  up=[z for z in xs if z>0];dn=[z for z in xs if z<=0]
  if min(len(up),len(dn))<2:return None
  p=(len(up)+1)/(len(xs)+2)
  def val(r):return step([1,0],w,[r,0],fee,first=False)[0]-step([0,1],w,[r,0],fee,first=False)[0]
  return p*sum(map(val,up))/len(up)+(1-p)*sum(map(val,dn))/len(dn),p
 a=est(rows);b=est(rows[:len(rows)//2]);c=est(rows[len(rows)//2:])
 if any(x is None for x in [a,b,c]):return None
 return a[0],min(b[0],c[0]),a[1],a[0]>0 and min(b[0],c[0])>0
def rows(rs):return [dict(origin=50+i,movement=r) for i,r in enumerate(rs)]
for prices in [[.02,-.01]*6,[.01,-.02]*6,[.02,0,-.001]*4,[.02]*6+[-.01]*6]:
 for w in [[1.,0.],[0.,1.],[.4,.6]]:
  for fee in [0.,.0001,.02]:
   a=policy.forecast(step,w,fee,70,rows(prices));b=expect(prices,w,fee)
   ck((a is None)==(b is None))
   if b:ck(close(a['increment_vs_cash'],b[0]) and close(a['min_split_increment'],b[1]) and close(a['p_up'],b[2]) and a['eligible']==b[3])
for bad in [True,-.01,.5,float('inf'),float('nan')]:reject(lambda:policy.forecast(step,[0.,1.],bad,70,rows([.01,-.001]*6)))
for bad in [True, -1.,float('inf'),float('nan')]:
 x=rows([.01,-.001]*6);x[4]['movement']=bad;reject(lambda:policy.forecast(step,[0.,1.],0.,70,x))
x=rows([.01,-.001]*6);x[4]['origin']=x[3]['origin'];reject(lambda:policy.forecast(step,[0.,1.],0.,70,x))
reject(lambda:policy.forecast(step,[0.,1.],0.,62,rows([.01,-.001]*6)))
states=[None,None];locks={};forecasts=scored=0;clock=time.monotonic_ns()-10**9;last=None
for i,r in enumerate(m.r3.fixture(3031,120),1):
 rx=clock+i*1000;op=60000*i
 e={'source':'SYNTHETIC-COLD','session_id':'SYNTHETIC-COLD-1','record_index':i,'received_mono_ns':rx,'open_ms':op,'event_ms':op+60000,'prior_witness':last,**{k:str(r[k]) for k in ('open','high','low','close','base_qty')}}
 prior=states[0]
 if i==60:
  for k,v in [('source','SYNTHETIC-OTHER'),('session_id','SYNTHETIC-OTHER'),('record_index',59),('record_index',61),('open_ms',op+60000),('prior_witness',rx)]:
   b=dict(e);b[k]=v;reject(lambda:m.advance(prior,b))
 out=[mm.advance(st,e) for mm,st in zip((m,base),states)]
 states=[o['state'] for o in out];a,b=[o['receipt'] for o in out]
 ck(states[0]['population']==states[1]['population'] and states[0]['feedback']==states[1]['feedback'] and states[0]['book']==states[1]['book'])
 if i>=50:
  l=a['decision']['lock'];f=l['pfr01_forecasts'];locks[i]=copy.deepcopy(l)
  x=dict(l);ident=x.pop('id');ck(ident==m.dig(x) and l['source']==e['source'] and l['session']==e['session_id'])
  ck(l['candidates']==b['decision']['lock']['candidates'])
  ck(all(a['decision']['paired_draft']['targets'][k]==b['decision']['paired_draft']['targets'][k] for k in ['fixed','static','random','cash']))
  for cid,v in f.items():
   h=[z for z in prior['feedback'] if z['candidate_id']==cid and z['target'] is True]
   hh={z['origin']:z['movement'] for z in h};ck(len(hh)==len(h) and l['candidates'][cid] is True and all(j in hh and j<=i-3 for j in v['origins']))
   z=expect([hh[j] for j in v['origins']],prior['route']['weights'],m.COST)
   ck(z is not None and close(z[0],v['increment_vs_cash']) and close(z[1],v['min_split_increment']) and close(z[2],v['p_up']) and z[3]==v['eligible'])
   forecasts+=1
  if l['selected'] is not None:ck(l['selected'] in f and f[l['selected']]['eligible'])
  if i>=52:
   s=a['settlement'];fs=locks[i-2]['pfr01_forecasts'];scores=s['pfr01_scores']
   ck(set(fs)==set(scores) and s['lock_id']==locks[i-2]['id'] and s['reference_start']==i-1 and s['reference_end']==i)
   for cid,v in scores.items():
    p=fs[cid]['p_up'];y=int(s['movement']>0);ck(v['origin']==i-2 and close(v['direction_brier'],(p-y)**2) and close(v['direction_logloss'],-math.log(p if y else 1-p)));scored+=1
 last=rx+100
ck(states[0]['paired']['closed_count']==69 and set(states[0]['pending'])=={'119','120'} and forecasts==scored+sum(len(locks[i]['pfr01_forecasts']) for i in [119,120]))
r=subprocess.run([sys.executable,'-B',str(A/'controls.py')],cwd=A,capture_output=True,text=True,check=True);v=json.loads(r.stdout);ck(v['checks']==368 and not v['actual_run'] and v['actual_reads']==0)
print(json.dumps({'status':'GO_SYNTHETIC_NATIVE_PFR01_ONLY','checks':n,'author_replay':368,'fixture_forecasts':forecasts,'mature_scores':scored,'actual_reads':0,'actual_run':False,'private_values_output':0,'real_orders':0},sort_keys=True))
