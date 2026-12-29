"""One next witnessed close for fixed private proposal; no positions/economics."""
import os,json,stat,time,signal,sys
from pathlib import Path
import proposal as P
R=P.R
PIN='4613a0c470c9904fbfadc0cbbfe69b5067b287288c3e52bd6960d16a502e83e6'
def private(p):
 P.need(p.is_file() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o600,'PRIVATE')
 return json.loads(p.read_bytes())
def stable(proposal,witness,service,binding):
 P.need(proposal['observed_service']==witness['observed_service']==service,'OBSERVED_EPOCH_CHANGED')
 p=proposal['binding'];P.need(p==witness['binding'],'WITNESS_BINDING')
 P.need({k:v for k,v in binding.items() if k!='last_index'}=={k:v for k,v in p.items() if k!='last_index'},'SESSION_SEGMENT_CHANGED')
 old=p['last_index'];n=binding['last_index'];P.need(type(n)is int and old<=n<=old+1,'NEXT_INDEX_MISSED')
 return n==old+1
def witness_ready(db,b,cut):
 g,seg,ix=b['generation'],b['segment'],b['last_index']
 z=db.execute('SELECT witness_mono FROM observations WHERE generation=? AND segment=? AND record_index=?',(g,seg,ix)).fetchall()
 P.need(len(z)==1,'MISSING_ROW')
 return z[0][0] is not None and z[0][0]<=cut
def next_fact(proposal,witness,service,binding,rows,cut):
 P.need(stable(proposal,witness,service,binding),'WAIT')
 P.need(len(rows)==6 and len(proposal['input_rows'])==6,'WINDOW')
 old=proposal['input_rows'][-1];new=rows[-1]
 P.need(rows[-2]==old and new['index']==old['index']+1 and new['label']==old['label']+60000,'NOT_STRICT_NEXT')
 P.need(proposal['minimum_label_exclusive']==old['label'] and old['witness']<=proposal['cut_mono_ns']<witness['witness_mono_ns']<new['rx']<new['witness']<=cut,'COMMIT_BEFORE_RECEIPT')
 n=P.numeric_domain()
 with P.decimal.localcontext(n.fixed_context(256)):
  a=n.price(old['bar']['c']);b=n.price(new['bar']['c'])
  direction='UP' if b>a else 'DOWN' if b<a else 'UNCHANGED'
 return {'schema':'df-fr/usdm-observed-predicate-pair/v1','observed_service':service,'binding':binding,'proposal_commit_witness':witness['witness_mono_ns'],'proposal_sha256':witness['proposal_sha256'],'fixed_predicates':proposal['predicates'],'reference_direction':direction,'new_closed_bar':new,'observation_cut_mono_ns':cut,'interpretation':'ARRIVAL_LATER_REFERENCE_CHANGE_ONLY_NOT_VALIDATED_PREDICTION','risk_mapping':'HOLD','cross_boot_db_custody':'UNKNOWN_NO_PERSISTED_BOOT','absolute_venue_clock':'HOLD'}
def alarm(*_): raise TimeoutError('DEADLINE')
def preflight():
 P.need(P.sha(Path(P.__file__))==PIN,'PIN')
 return P.preflight()
STAGE='DEPENDENCY_IMPORT'
def live():
 global STAGE
 os.umask(0o077)
 STAGE='OBSERVATION_AUTHORIZATION'
 P.need(P.sha(Path(P.__file__))==PIN,'PIN')
 mark=private(R/'observe-authorized.json')
 P.need(mark=={'scope':'ONE_NEXT_USDM_CLOSED_REFERENCE_OBSERVATION_NO_ECONOMICS','observer_entry_sha256':P.sha(Path(__file__)),'proposal_entry_sha256':PIN},'AUTH')
 STAGE='DEPENDENCY_IMPORT';a,s=preflight()
 STAGE='OBSERVATION_RESERVATION';P.store(R/'observe-reservation.json',{'status':'ONE_OBSERVATION_RESERVED'})
 STAGE='OBSERVATION_WAIT'
 P.need(private(R/'technical.json')['status']=='PASS_PRIVATE_FORWARD_PREDICATE_COMMIT_ONLY','PROPOSAL_NOT_COMMITTED')
 p=private(R/'proposal.private.json');w=private(R/'commit-witness.private.json')
 P.need(w['proposal_sha256']==P.sha(R/'proposal.private.json') and p['cut_mono_ns']<w['witness_mono_ns'],'WITNESS')
 deadline=w['witness_mono_ns']+90_000_000_000
 first=P.snapshot();P.need(first==p['observed_service']==w['observed_service'],'EPOCH')
 P.need(time.monotonic_ns()<deadline,'EXPIRED')
 signal.signal(signal.SIGALRM,alarm);signal.setitimer(signal.ITIMER_REAL,max(0.001,(deadline-time.monotonic_ns())/1e9))
 try:
  fact=None
  while True:
   P.source_unheld();before=P.snapshot();P.need(before==first,'EPOCH')
   cut=time.monotonic_ns();P.need(cut<deadline,'EXPIRED')
   STAGE='SOURCE_STATE';db=a.ro(P.K)
   try:
    b=P.source_state(db,s,before['epoch'],cut)
    if stable(p,w,before,b) and witness_ready(db,b,cut):
     STAGE='WITNESSED_WINDOW';rows=a.krows(db,s,before['epoch'],cut,s.SCOPE)
     STAGE='OBSERVATION_MATCH';fact=next_fact(p,w,before,b,rows,cut)
   finally:db.close()
   P.need(P.snapshot()==first,'EPOCH');P.source_unheld()
   if fact is not None:break
   STAGE='OBSERVATION_WAIT';time.sleep(min(1,max(0,(deadline-time.monotonic_ns())/1e9)))
  P.need(time.monotonic_ns()<deadline,'EXPIRED')
  STAGE='COMMIT_OBSERVATION';P.store(R/'next-close.private.json',fact)
  STAGE='COMMIT_OBSERVATION_WITNESS';after=time.monotonic_ns();P.need(after<deadline and P.snapshot()==first,'EPOCH_OR_DEADLINE');P.source_unheld()
  P.store(R/'next-close-witness.private.json',{'private_observation_sha256':P.sha(R/'next-close.private.json'),'commit_witness_mono_ns':after,'observed_service':first})
  P.store(R/'observe-technical.json',{'status':'PASS_ONE_NEXT_CLOSED_REFERENCE_PAIR_ONLY','observations':1,'predicates_fixed':12,'market_values_output':0,'predicates_output':0,'reference_direction_output':0,'source_times_output':0,'data_hashes_output':0,'positions_proposed':0,'economic_scoring':0,'real_orders':0,'virtual_fills':0,'network_requests':0,'formal_qualification':'NOT_EVALUATED','cross_boot_db_custody':'UNKNOWN_NO_PERSISTED_BOOT','absolute_venue_clock':'HOLD'})
 finally:signal.setitimer(signal.ITIMER_REAL,0)
if __name__=='__main__':
 if sys.argv[1:]==['--preflight']:
  try:preflight();print(json.dumps({'status':'PASS_OBSERVER_PUBLIC_IMPORT_PREFLIGHT_ONLY','market_values_output':0,'source_reads':0,'network_requests':0,'reservations_created':0}))
  except Exception as e:P.failure('DEPENDENCY_IMPORT',e,'observe-preflight-hold-technical.json');sys.exit(78)
 elif not sys.argv[1:]:
  try:live();print((R/'observe-technical.json').read_text())
  except Exception as e:P.failure(STAGE,e,'observe-hold-technical.json');sys.exit(78)
 else:sys.exit(78)
