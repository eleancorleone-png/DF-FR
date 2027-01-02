from consumer import *
from diagnostics import summarize
import os,tempfile,time
os.umask(0o077);n=0
def ck(x):
 global n
 assert x,n+1;n+=1
def reject(fn):
 try:fn()
 except ValueError:ck(True)
 else:ck(False)
base=types.ModuleType('full_unchanged_generated_continuous_r1');base.__file__=str(P);exec(compile(RAW,str(P),'exec'),base.__dict__);full=base.Continuous();m=Consumer();o=m.o
def item(i):
 rx=time.monotonic_ns();p=str(100+.03*i+.24*math.sin(i/4)+.07*math.cos(i/2))
 return {'source_index':i+100,'seq':i+100,'witness':time.monotonic_ns(),'event':{'session_id':'GEN-SYNTHETIC','record_index':i,'received_mono_ns':rx,'open_ms':60000*(i+10),'event_ms':60000*(i+10)+59999,'open':p,'high':p,'low':p,'close':p,'base_qty':'2','source':'synthetic-supply','prior_witness':None}}
def parity(state,receipt,baseline):
 c=state['arms']['C_original_continuous']['treatments'][NOMINAL];f=baseline['state']['treatments'][NOMINAL]
 for k in ('pools','feedback','books','routes'):ck(c[k]['continuous']==f[k]['continuous'])
 ck(c['controls']==f['controls'])
 r=receipt['arms']['C_original_continuous'];q=baseline['receipt'];ck(r['decision']['plans'][NOMINAL]['continuous']==q['decision']['plans'][NOMINAL]['continuous'])
 if r['settlement'] is not None:
  ck(r['settlement']['results'][NOMINAL]['continuous']==q['settlement']['results'][NOMINAL]['continuous'])
  ck(r['settlement']['results'][NOMINAL]['controls']==q['settlement']['results'][NOMINAL]['controls'])
receipts=[];attempt={a:0 for a in ARMS};accept={a:0 for a in ARMS};children={a:0 for a in ARMS}
with tempfile.TemporaryDirectory(dir=Path(__file__).parent,prefix='synthetic-') as p:
 db=Path(p)/'native.sqlite';o.init_db(db);items=[item(i) for i in range(1,51)]
 out=o.warmup(m,items);baseline=o.warmup(full,items);bs=o.obj(o.canon(baseline['state']));parity(out['state'],out['receipt'],baseline);o.persist(db,items[-1],out['state'],out['receipt'])
 for i in range(50,90):
  if i>50:
   x=item(i);old=o.previous(db);old_s=o.obj(old[5]);e=dict(x['event']);e['prior_witness']=old[-1]
   out=o.advance_next(m,db,x);baseline=full.advance(bs,e);bs=o.obj(o.canon(baseline['state']));parity(out['state'],out['receipt'],baseline)
   o.persist(db,x,out['state'],out['receipt']);ck(o.previous(db)[5:7]==(o.canon(out['state']),o.canon(out['receipt'])))
  s=out['state'];r=out['receipt'];receipts.append(copy.deepcopy(r))
  for a in ARMS:
   q=r['arms'][a]['decision']['plans'][NOMINAL]['continuous'];t=s['arms'][a]['treatments'][NOMINAL]
   ps=q['proposal_attempts'];ck(len(ps)==(2 if (i-50)%5==0 else 0));attempt[a]+=len(ps)
   for p0 in ps:
    accept[a]+=int(p0['accepted']);children[a]+=int(p0['accepted'] and p0['parent_id'] is not None)
    if a=='A_broad':ck(p0['spec']['cap'] in (.25,.5,1.))
    if a=='B_light':ck(p0['spec']['cap']==.5)
    if p0['parent_id'] is not None:
     cid=p0['parent_id'];h=[x for x in t['feedback']['continuous'] if x['id']==cid and x['available_index']<i]
     ck(len(h)==p0['parent_evaluation']['support'] and h)
     if a=='D_adaptive_cap':
      parent=old_s['arms'][a]['treatments'][NOMINAL]['pools']['continuous'][cid]['spec']
      ck(p0['spec']['cap']==adaptive_cap(parent,[x['net'] for x in h]))
   for v in q['candidates'].values():
    ck(v is None or 0<=v<=(.5 if a=='B_light' else 1.))
   if i>=52:ck(r['arms'][a]['settlement']['origin']==i-2)
 ck(all(x==16 for x in attempt.values()) and all(x>0 for x in children.values()))
 ck(all(len(s['arms'][a]['pending'])==2 for a in ARMS))
 with o.connect(db,'ro') as conn:ck(conn.execute('select count(*),count(witness_done) from commits').fetchone()==(40,40))
 ck(adaptive_cap({'cap':.5},[.01])==1. and adaptive_cap({'cap':.5},[-.03])==.25)
 reject(lambda:score_policy('A_broad',[{'id':'x','net':.1,'available_index':53}],'x',53))
 ck(score_policy('A_broad',[{'id':'x','net':.01,'available_index':52}],'x',53)['score']==.01)
 ck(score_policy('B_light',[{'id':'x','net':.01,'available_index':52}],'x',53) is None)
 report=summarize(s,receipts);ck(all(report['arms'][a]['attempted']==16 and report['arms'][a]['mature_intervals']==38 and report['arms'][a]['reserved_candidate_origin_slots']==640 and report['arms'][a]['unused_candidate_origin_slots']+report['arms'][a]['candidate_decision_evaluations']==640 and report['arms'][a]['valid_candidate_origin_evaluations']<=report['arms'][a]['candidate_decision_evaluations'] for a in ARMS));print('effective', {a:(report['arms'][a]['candidate_decision_evaluations'],report['arms'][a]['unique_admitted_behavior_paths_with_origin'],report['arms'][a]['valid_candidate_origin_evaluations'],report['arms'][a]['unused_candidate_origin_slots']) for a in ARMS});print('PASS_SUPPLY_SIDE_SYNTHETIC_ONLY',n,'locks=40 mature=38 pending=2 attempts',attempt,'accepted',accept,'accepted_children',children)
