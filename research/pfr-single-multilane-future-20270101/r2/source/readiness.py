"""Read-only source readiness diagnostic. Never consumes prices or creates strategy lock."""
import os,stat,fcntl,time,json
from pathlib import Path
import combined as c
R=Path(__file__).resolve().parent
N=50;FRESH_NS=120*10**9;MIN_FUTURE_NS=600*10**9
def active_lock(path):
 try:
  fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
  try:
   st=os.fstat(fd)
   c.need(stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode)==0o600,'LOCK_FILE')
   try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
   except BlockingIOError:return True
   fcntl.flock(fd,fcntl.LOCK_UN);return False
  finally:os.close(fd)
 except FileNotFoundError:return False
def lane(j,db,source,clock=time.monotonic_ns):
 if not active_lock(db.with_suffix(db.suffix+'.writerlock')):return 'NOT_ACTIVE'
 with j.opened(db,'ro',source=source) as q:
  q.execute('PRAGMA query_only=ON');q.execute('BEGIN')
  sess=q.execute("SELECT generation,connected_mono FROM sessions WHERE state='ACTIVE'").fetchall()
  if len(sess)!=1:return 'NOT_ACTIVE'
  g,cn=sess[0]
  seg=q.execute("SELECT segment,last_index FROM segments WHERE generation=? AND state='ACTIVE'",(g,)).fetchall()
  if len(seg)!=1:return 'NOT_ACTIVE'
  sid,n=seg[0];cut=clock()
  if cn>cut or cn+c.DURATION*10**9-cut<MIN_FUTURE_NS:return 'INSUFFICIENT_FUTURE_WINDOW'
  if n<N:return 'IMMATURE_50'
  bad=q.execute("SELECT 1 FROM observations WHERE generation=? AND (witness_mono IS NULL OR witness_mono<=received_mono OR witness_mono>?) LIMIT 1",(g,cut)).fetchone()
  if bad:return 'WITNESS_PENDING_OR_UNCERTAIN'
  rows=q.execute("SELECT seq,record_index,open_ms,event_ms,received_mono,witness_mono FROM observations WHERE generation=? AND segment=? ORDER BY record_index DESC LIMIT 50",(g,sid)).fetchall()[::-1]
  if len(rows)!=N or rows[-1][1]!=n or rows[0][1]!=n-N+1:return 'CONTINUITY_UNKNOWN'
  if any(not (type(seq)is int and type(idx)is int and type(o)is int and type(e)is int and type(rx)is int and type(w)is int and o<=e and cn<rx<w<=cut) for seq,idx,o,e,rx,w in rows):return 'CONTINUITY_UNKNOWN'
  if any(not (b[0]>a[0] and b[1]==a[1]+1 and b[2]==a[2]+60000 and b[3]>a[3] and b[4]>a[5]) for a,b in zip(rows,rows[1:])):return 'CONTINUITY_UNKNOWN'
  if cut-rows[-1][5]>FRESH_NS:return 'NO_RECENT_WITNESS'
 if not active_lock(db.with_suffix(db.suffix+'.writerlock')):return 'NOT_ACTIVE'
 return 'READY_50_PREHEAT_ONLY'
def gate():
 # Source proof direct; min lease only measures present source readiness.
 c.safe_dir(R);c.host_guard();p,t,s,j,b,m=c.modules();j.R=R
 cfg=c.private(R/'batch-prelock.private.json');c.directory_proof(cfg,MIN_FUTURE_NS)
 c.need(c.private(R/'run-authorized.json')=={**c.auth(c.RUN_SCOPE),'selected_count':len(cfg['symbols']),'prelock_private_sha':c.sha(R/'batch-prelock.private.json')},'RUN_AUTH')
 marker=c.private(R/'run-attempt.json')
 c.need(type(marker.get('connections_reserved'))is int and type(marker.get('retries'))is int and marker=={'connections_reserved':1,'retries':0,'scope':c.RUN_SCOPE},'RUN_ATTEMPT')
 c.need(not (R/'run-technical.json').exists(),'ALREADY_TERMINAL')
 url=c.WS+'/'.join(q.lower()+'@kline_1m' for q in cfg['symbols'])
 counts={}
 for i,q in enumerate(cfg['symbols']):
  path=R/('lane-%03d'%i)/'live.sqlite'
  try:st=lane(j,path,url+'#lane='+q)
  except Exception:st='READINESS_UNKNOWN'
  counts[st]=counts.get(st,0)+1
 c.need(not (R/'run-technical.json').exists(),'ALREADY_TERMINAL')
 return {'status':'SOURCE_READINESS_DIAGNOSTIC_ONLY','selected_count':len(cfg['symbols']),'counts':counts,'preheat_only':True,'strategy_lock_created':False,'actual_market_requests':0,'economic_values_output':0,'real_orders':0}
if __name__=='__main__':
 try:print(json.dumps(gate(),sort_keys=True))
 except Exception:print(json.dumps({'status':'HOLD_SOURCE_READINESS_UNAVAILABLE','actual_market_requests':0,'economic_values_output':0,'real_orders':0}))
