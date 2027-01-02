from pathlib import Path
from fractions import Fraction as F
import sys,time,tempfile,types,math,hashlib,copy,statistics
h=Path.home();root=h/'df-fr-risk-supply-20270102-source-only-r2';assert hashlib.sha256((root/'consumer.py').read_bytes()).hexdigest()=='326d4a5c07bf4c34d1efdcbcc4ac63c64544809ee8ab3482361513ee9112a783'
sys.path.insert(0,str(root))
import consumer as c
from diagnostics import summarize
n=0
def ck(x):
 global n
 assert x,n+1;n+=1
def eq(a,b):return math.isclose(float(a),float(b),rel_tol=1e-9,abs_tol=1e-12)
def item(i,mode):
 rx=time.monotonic_ns();px=1000+(-1)**(i//7)*i/8 if mode==0 else 1000-i/8+2*math.sin(i/3)
 return {'source_index':i+300,'seq':i+500,'witness':time.monotonic_ns(),'event':{'session_id':'SYNTHETIC-COLD-SUPPLY','record_index':i,'received_mono_ns':rx,'open_ms':60000*(i+30),'event_ms':60000*(i+30)+59999,'open':str(px),'high':str(px),'low':str(px),'close':str(px),'base_qty':'7','source':'synthetic-independent','prior_witness':None}}
counts=[]
for mode in (0,1):
 base=types.ModuleType('independent_full_base');base.__file__=str(c.P);exec(compile(c.P.read_bytes(),str(c.P),'exec'),base.__dict__);full=base.Continuous();m=c.Consumer();o=m.o
 with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as p:
  db=Path(p)/'native.sqlite';o.init_db(db);items=[item(i,mode) for i in range(1,51)];out=o.warmup(m,items);bo=o.warmup(full,items);b=o.obj(o.canon(bo['state']));o.persist(db,items[-1],out['state'],out['receipt']);rs=[]
  for i in range(50,90):
   old=None
   if i>50:
    x=item(i,mode);prev=o.previous(db);old=o.obj(prev[5]);e=dict(x['event']);e['prior_witness']=prev[-1];out=o.advance_next(m,db,x);bo=full.advance(b,e);b=o.obj(o.canon(bo['state']));o.persist(db,x,out['state'],out['receipt']);ck(o.previous(db)[5:7]==(o.canon(out['state']),o.canon(out['receipt'])))
   s,r=out['state'],out['receipt'];rs.append(copy.deepcopy(r))
   t=s['arms']['C_original_continuous']['treatments'][c.NOMINAL];u=bo['state']['treatments'][c.NOMINAL]
   for k in ['pools','feedback','books','routes']:ck(t[k]['continuous']==u[k]['continuous'])
   ck(t['controls']==u['controls'])
   for a in c.ARMS:
    z=r['arms'][a];dec=z['decision']['plans'][c.NOMINAL]['continuous'];q=s['arms'][a]['treatments'][c.NOMINAL]
    ck(len(dec['proposal_attempts'])==(2 if (i-50)%5==0 else 0))
    if not dec['candidates']:ck(dec['route_target']==0.)
    if a=='C_original_continuous':
     ck(dec==bo['receipt']['decision']['plans'][c.NOMINAL]['continuous'])
     if i>=52:ck(z['settlement']['results'][c.NOMINAL]['continuous']==bo['receipt']['settlement']['results'][c.NOMINAL]['continuous'])
    if a=='D_adaptive_cap' and old:
     oo=old['arms'][a]['treatments'][c.NOMINAL];oldpool=oo['pools']['continuous'];hist=oo['feedback']['continuous']
     for p0 in dec['proposal_attempts']:
      parent=p0['parent_id']
      if parent is not None:
       past=[x['net'] for x in hist if x['id']==parent];wealth=peak=1.;dd=0.
       ck(all(x['available_index']<i for x in hist))
       for v in past:
        wealth*=1+v;peak=max(peak,wealth);dd=max(dd,1-wealth/peak)
       caps=(.25,.5,1.);j=caps.index(oldpool[parent]['spec']['cap']);want=caps[max(0,j-1)] if dd>.02 or wealth<1 else caps[min(2,j+1)] if wealth>1 else caps[j]
       ck(p0['spec']['cap']==want)
    if i>=52:
     oo=old['arms'][a]['treatments'][c.NOMINAL];v=z['settlement']['results'][c.NOMINAL]['continuous']['route'];prev=oo['routes']['continuous'];targ=F(str(v['target']));w=F(str(prev['weights'][0]));delta=abs(targ-w)
     ck(eq(v['net'],(1-F('0.001')*delta)*(1+F(str(v['gross'])))-1) and eq(v['fee_fraction'],F('0.001')*delta))
     ck(eq(q['routes']['continuous']['wealth'],F(str(prev['wealth']))*(1+F(str(v['net'])))))
   if i==50:
    pa=[r['arms'][a]['decision']['plans'][c.NOMINAL]['continuous']['proposal_attempts'] for a in c.ARMS]
    ck(all(pa[0][j]['spec']==pa[2][j]['spec']==pa[3][j]['spec'] for j in (0,1)))
   ck(z['real_orders']==z['actual_fills']==0)
  report=summarize(s,rs);ck(all(report['arms'][a]['attempted']==16 and report['arms'][a]['mature_intervals']==38 for a in c.ARMS))
  for a in c.ARMS:
   ar=report['arms'][a];paths=[v for rr in rs for v in rr['arms'][a]['decision']['plans'][c.NOMINAL]['continuous']['candidates'].values()]
   ck(ar['reserved_candidate_origin_slots']==640 and ar['candidate_decision_evaluations']==len(paths) and ar['unused_candidate_origin_slots']==640-len(paths))
   ck(ar['valid_candidate_origin_evaluations']==sum(v is not None for v in paths))
   ck(eq(ar['positive_candidates_per_proposal_attempt'],ar['positive_mature_complete_so_far']/16))
   ck(eq(ar['positive_candidates_per_valid_candidate_origin_evaluation'],ar['positive_mature_complete_so_far']/sum(v is not None for v in paths)))
  counts.append({a:report['arms'][a]['candidate_decision_evaluations'] for a in c.ARMS})
print('PASS_ALT_SYNTHETIC_SUPPLY_R2',n,'counts',counts)
