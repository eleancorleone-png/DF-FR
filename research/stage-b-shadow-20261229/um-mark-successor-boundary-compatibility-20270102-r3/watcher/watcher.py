"""Single prearmed, local boundary watcher. Source-only; no actual connector.
Local program owns time/witness and the immutable one-request reserve."""
import os,time,json,hashlib
from pathlib import Path
import mark_shared as M
import resident as S
NS=10**9
WATCH_DEPLOY=Path.home()/'df-fr-um-shared-funding-boundary-watcher-20270102-future-private-r3'
def need(v,r='WATCH_HOLD'):
 if not v:raise ValueError(r)
def immutable_bytes(root,name,raw):
 S.private_root(root);need(type(raw)is bytes and 0<len(raw)<=M.F.MAX_HISTORY_BYTES)
 fd=os.open(root/name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
 fd=os.open(root,os.O_DIRECTORY)
 try:os.fsync(fd)
 finally:os.close(fd)
CAUSES=frozenset(('WATCHER_ADMISSION','MARK_GENERATION_CHANGED','MARK_WITNESS_OR_SEGMENT','SCHEDULE_CHANGED','BOUNDARY_COVERAGE','LEASE','MARK_DB_SCHEMA','MARK_DB_SOURCE','READ_BUDGET'))
def cause_code(e):
 return e.args[0] if type(e)is ValueError and len(e.args)==1 and type(e.args[0])is str and e.args[0] in CAUSES else 'UNKNOWN'
def terminal(root,reason,cause='NOT_APPLICABLE'):
 S.marker(root,'watch-terminal.json',{'reason':reason,'cause':cause,'raw_values_output':0,'economic_values_output':0,'actual_payment':'UNKNOWN'})
 return reason
def mark_status(path,scope,cfg,cut,g,seg,boundary,locked_event):
 # Narrow private metadata only, no raw/canonical/economic output.
 with M.short_read(path) as q:
  M.db_contract(q,scope,cfg)
  active=q.execute("SELECT g FROM sessions WHERE state='ACTIVE'").fetchall()
  need(active==[(g,)],'MARK_GENERATION_CHANGED')
  latest=q.execute('SELECT event_ms,g,segment,received_mono,witness_mono,next_funding_ms FROM observations WHERE g=? AND witness_mono<=? ORDER BY seq DESC LIMIT 1',(g,cut)).fetchone()
  need(latest is not None and latest[2]==seg and type(latest[4])is int and latest[3]<latest[4]<=cut and cut-latest[4]<=M.FRESH,'MARK_WITNESS_OR_SEGMENT')
  if latest[0]<boundary:
   need(latest[5]==boundary,'SCHEDULE_CHANGED')
   return None,max(1,min(30,(boundary-latest[0])/1000-30))
  need(q.execute('SELECT count(*) FROM observations WHERE g=? AND segment=? AND event_ms>=? AND event_ms<? AND next_funding_ms!=? AND witness_mono<=?',(g,seg,locked_event,boundary,boundary,cut)).fetchone()==(0,),'SCHEDULE_CHANGED')
  pre=q.execute('SELECT event_ms,next_funding_ms,witness_mono FROM observations WHERE g=? AND segment=? AND event_ms<? AND witness_mono<=? ORDER BY event_ms DESC LIMIT 3',(g,seg,boundary,cut)).fetchall()
  post=q.execute('SELECT event_ms,witness_mono FROM observations WHERE g=? AND segment=? AND event_ms BETWEEN ? AND ? AND witness_mono<=? ORDER BY event_ms LIMIT 1',(g,seg,boundary+15000,boundary+18000,cut)).fetchone()
 if latest[0]<boundary+15000:return None,1
 if post is None and latest[0]<=boundary+18000:return None,1
 need(len(pre)==3 and all(x[1]==boundary and type(x[2])is int and x[2]<=cut for x in pre) and post is not None and type(post[1])is int and post[1]<=cut,'BOUNDARY_COVERAGE')
 return (pre[-1][0],post[0]),0
def watch(*,root,path,scope,cfg,m,mark_scope_id,lane_claim_id,prior_scope,prior_symbol,expected_boundary,reservations,clock,guard,capture,strict):
 # Source-only fixture gate. Future reviewed host must bind current Mark
 # source authority and official capture callback, not arbitrary arguments.
 if scope==M.FIXTURE:need(root.parent==M.R and root.name.startswith('fixture-') and reservations.parent==root,'SOURCE_ONLY_WATCHER')
 else:need(scope==M.SCOPE and root==WATCH_DEPLOY and Path(__file__).resolve().parent==root and M.R==M.DEPLOY and reservations==M.DEPLOY/'funding-reservations','SOURCE_ONLY_WATCHER')
 need(not any(os.path.lexists(root/n) for n in ('boundary-lock.private.json','history-plan.private.json','watch-terminal.json','history-response.private.json','history-receipt.private.json','final-rate-reference.private.json')),'NO_RETRY')
 S.private_root(root);stage='BOUNDARY_LOCK'
 try:
  guard();now=clock.monotonic_ns();fact=M.schedule_fact(path,scope,cfg,now)
  boundary=fact['next_funding_ms'];need(type(expected_boundary)is int and boundary==expected_boundary and fact['event_ms']<boundary and fact['witness_mono_ns']<=now)
  S.marker(root,'boundary-lock.private.json',{'scope':'PREDECLARED_ONE_MARK_BOUNDARY','mark_scope_id':mark_scope_id,'lane_claim_id':lane_claim_id,'fact':fact,'locked_ns':now})
  stage='BOUNDARY_WATCH'
  while True:
   guard();now=clock.monotonic_ns();need(now<cfg['lease_end_ns'],'LEASE')
   found,delay=mark_status(path,scope,cfg,now,fact['generation'],fact['segment'],boundary,fact['event_ms'])
   if found is not None:break
   clock.sleep(delay)
  stage='BOUNDARY_PROOF';base=M.base_history_plan(path,scope,cfg,m,*found,mark_scope_id,lane_claim_id)
  need(base['boundary_ms']==boundary,'BOUNDARY_CHANGED')
  plan=M.window_plan(base,prior_scope,prior_symbol)
  S.marker(root,'history-plan.private.json',{'base':base,'window':plan})
  stage='MATURITY_WAIT'
  while clock.monotonic_ns()<plan['earliest_request_ns']:
   guard();clock.sleep(min(10,(plan['earliest_request_ns']-clock.monotonic_ns())/NS))
  guard();now=clock.monotonic_ns()
  if now>=plan['expires_ns'] or now+M.W.MAX_RX>=plan['expires_ns']:return terminal(root,'MISSED_HISTORY_WINDOW')
  # Reserve before any actual request. Never re-age or retry empty response.
  stage='REQUEST_RESERVATION';S.marker(reservations,plan['request_reservation_key']+'.attempt.private.json',{'scope':M.W.SCOPE,'plan_id':plan['plan_id'],'request_reservation_key':plan['request_reservation_key'],'requests_reserved':1,'retries':0,'reserved_ns':now,'submission_if_interrupted':'UNKNOWN'})
  stage='RECEIVE';raw,start,rx=capture(plan)
  immutable_bytes(root,'history-response.private.json',raw)
  wit=clock.monotonic_ns()
  receipt={'scope':M.W.SCOPE,'plan_id':plan['plan_id'],'boot':plan['boot'],'clock':plan['clock'],'requested_url':plan['url'],'final_url':plan['url'],'status':200,'complete':True,'request_start_ns':start,'receive_ns':rx,'witness_ns':wit,'raw_sha256':M.F.raw_digest(raw)}
  S.marker(root,'history-receipt.private.json',receipt)
  stage='FINAL_PARSER';result=M.parse_window(base,plan,receipt,raw,strict)
  S.marker(root,'final-rate-reference.private.json',result)
  return terminal(root,'FINAL_REGULAR_REFERENCE_ONLY')
 except Exception as e:
  return terminal(root,'HOLD_'+stage+'_NO_RETRY',cause_code(e))
if __name__=='__main__':raise SystemExit(78)
