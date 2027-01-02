from observer import *
import tempfile,math
os.umask(0o077);n=0
def ck(v):
 global n
 assert v,n+1;n+=1
def reject(f):
 try:f()
 except (ValueError,FileNotFoundError):ck(True)
 else:ck(False)
ns='a'*64;boot='SYNTHETIC';sid=load_session(ns,1,2);now=time.monotonic_ns()-10**6
z={'open_ms':1700000040000,'received_ns':now-50,'seq':100,'source_index':100,'witness_ns':now-40}
u={'boot':boot,'db_identity':[1,2],'generation':1,'invocation':'SYNTHETIC','namespace':ns,'segment':2,'source':SOURCE,'start_ns':now-100}
c={'status':CUT,'relation':'SAME_HEALTHY_SOURCE_SEPARATE_FRESH_WINDOW','formal_qualification':'NOT_EVALUATED','boot':boot,'namespace':ns,'source_db_identity':[1,2],'cold_complete_mono_ns':now,'last_done_mono_ns':now-30,'terminal_ready_ns':now-20,'last_authority':u,'last_exposure':z}
b={'source':SOURCE};ep={'boot':boot,'invocation':'SYNTHETIC','start_mono_ns':now-100};lineage={'boot':boot,'source':SOURCE,'namespace':ns,'new_db_identity':[1,2]}
def item(j,i=None):
 rx=time.monotonic_ns();op=100+.12*j+2*math.sin(j/3);cl=op+.5*math.cos(j/2);x=z['open_ms']+j*60000
 e={'session_id':sid,'record_index':j if i is None else i,'received_mono_ns':rx,'open_ms':x,'event_ms':x+60000,'open':str(op),'high':str(max(op,cl)+1),'low':str(min(op,cl)-1),'close':str(cl),'base_qty':'3','source':SOURCE,'prior_witness':None}
 return {'event':e,'source_index':100+j,'seq':100+j,'witness':time.monotonic_ns()}
rows=[item(j) for j in range(1,51)];cut=time.monotonic_ns();snap={'rows':rows,'generation':1,'segment':2,'offset':100,'next_source_index':151}
geometry(c,ep,b,snap,cut,lineage);ck(True)
reject(lambda:geometry(c|{'cold_complete_mono_ns':rows[0]['event']['received_mono_ns']},ep,b,snap,cut,lineage))
reject(lambda:geometry(c,ep|{'invocation':'OTHER'},b,snap,cut,lineage))
reject(lambda:geometry(c,ep,b,snap|{'rows':rows[:-1]},cut,lineage))
reject(lambda:geometry(c|{'status':'UNPROVEN'},ep,b,snap,cut,lineage))
reject(lambda:ProductionConsumer());reject(lambda:authorization(None));reject(lambda:actual())
# Actual-shaped native configuration, purely invented event values and clock.
# No actual root, authority, process, source DB or network.
m=S.Consumer()
with tempfile.TemporaryDirectory(dir=R,prefix='fixture-host-') as td:
 d=Path(td);db=d/'native.sqlite';O.init_db(db);pre,snap0=O.prepare_preheat(snap,cut);after=time.monotonic_ns();guard=lambda:None;binding='a'*64
 x=item(51,50);bad=copy.deepcopy(x);bad['seq']+=1
 reject(lambda:compute_commit(db,bad,m,guard,binding_sha=binding,preheat=pre,arm_after=after));ck(O.previous(db) is None)
 timings=[]
 for i in range(50,80):
  started=time.monotonic();x=item(i+1,i);compute_commit(db,x,m,guard,binding_sha=binding,preheat=pre if i==50 else None,arm_after=after if i==50 else None)
  ck(prefix(db,binding)[0]==i);timings.append(time.monotonic()-started)
  if i%20==0:print('SYNTHETIC_PROGRESS',i,round(max(timings),3),flush=True)
 final=O.obj(O.previous(db)[5]);ck(all(final['arms'][a]['treatments'][S.NOMINAL]['routes']['continuous']['mature']==28 and len(final['arms'][a]['pending'])==2 for a in S.ARMS));ck(max(timings)<60)
 count=technical_counts(db,binding);ck(all(count[a]['attempts']==12 and count[a]['reserved_candidate_origins']==480 for a in S.ARMS))
 sd=D.summarize(final,receipts(db));ck(all(x['pending_unscored']==2 and x['mature_intervals']==28 and x['reserved_candidate_origin_slots']==480 for x in sd['arms'].values()))
 with O.connect(db,'ro') as q:
  rows2=q.execute('SELECT i,state,receipt,source_receive FROM commits ORDER BY i').fetchall()
  for k in (1,len(rows2)-1):
   i,sb,rb,rx=rows2[k];old=O.obj(rows2[k-1][1]);s0=O.obj(sb);rr=O.obj(rb)
   bad=copy.deepcopy(rr);bad['arms']['A_broad']['decision']['plans'][S.NOMINAL]['continuous']['route_target']=.123456
   reject(lambda:validate_arms(s0,bad,i,rx,old))
 reject(lambda:compute_commit(db,x,m,guard,binding_sha=binding));reject(lambda:prefix(db,'b'*64))
 print('PASS_SUPPLY_LONG_HOST_TARGETED_SYNTHETIC_ONLY',n,'locks=30 mature=28 pending=2 allocated_proposals_per_arm=12 reserved_slots_per_arm=480')
