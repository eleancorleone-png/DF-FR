"""Synthetic technical readiness database only; no existing source DB reads."""
import os,json,sqlite3,stat
from pathlib import Path
import gate as G
R=Path(__file__).resolve().parent;N=0
def ck(x):
 global N
 assert x;N+=1
def setup(name,n=60,w=60,state='ACTIVE',session='ACTIVE',source='synthetic',scope='SYNTHETIC'):
 p=R/name;p.mkdir(mode=0o700);db=p/'db.sqlite'
 fd=os.open(db,os.O_CREAT|os.O_EXCL|os.O_RDWR,0o600);os.close(fd)
 with sqlite3.connect(db) as d:
  d.execute('PRAGMA application_id=1145459274') # corrected explicitly below
  d.execute(f'PRAGMA application_id={0x4446524a}')
  d.execute('CREATE TABLE meta(singleton,scope,source)')
  d.execute('INSERT INTO meta VALUES(1,?,?)',(scope,source))
  d.execute('CREATE TABLE sessions(generation,state)')
  d.execute('INSERT INTO sessions VALUES(1,?)',(session,))
  d.execute('CREATE TABLE segments(generation,segment,state,last_index)')
  d.execute('INSERT INTO segments VALUES(1,1,?,?)',(state,n))
  d.execute('CREATE TABLE observations(generation,segment,record_index,witness_mono)')
  d.executemany('INSERT INTO observations VALUES(1,1,?,?)',[(i,i+100 if i<=w else None) for i in range(1,n+1)])
 return p,db
def check_case(name,status,**kw):
 p,db=setup(name,**kw);calls=[];res=p/'results'
 got=G.dispatch('sol',db,'synthetic','SYNTHETIC',res,p,True,lambda r:calls.append(r))
 ck(got==status);ck(len(calls)==int(status=='READY'))
 return p,db
def main():
 os.umask(0o077)
 p,db=check_case('ready','READY')
 (p/'results').mkdir(mode=0o700);(p/'results'/'sol-segment-1-reservation.json').touch()
 calls=[];ck(G.dispatch('sol',db,'synthetic','SYNTHETIC',p/'results',p,True,lambda r:calls.append(r))=='ALREADY_RESERVED_OR_COMPLETE' and not calls)
 # A distinct later active segment is eligible independently of old reserve.
 with sqlite3.connect(db) as d:
  d.execute("UPDATE sessions SET state='INTERRUPTED'");d.execute("INSERT INTO sessions VALUES(2,'ACTIVE')")
  d.execute("UPDATE segments SET state='INTERRUPTED'");d.execute("INSERT INTO segments VALUES(2,2,'ACTIVE',60)")
  d.executemany('INSERT INTO observations VALUES(2,2,?,?)',[(i,i+300) for i in range(1,61)])
 ck(G.ready('sol',db,'synthetic','SYNTHETIC',p/'results',p,True)=='READY')
 (p/'sol-segment-2-technical.json').touch();ck(G.ready('sol',db,'synthetic','SYNTHETIC',p/'results',p,True)=='ALREADY_RESERVED_OR_COMPLETE')
 check_case('immature','NOT_READY',n=59,w=59)
 check_case('missing-witness','WAIT_WITNESS',w=59)
 check_case('stopped-segment','HOLD_OR_NOT_ACTIVE',state='CLOSED')
 check_case('stopped-session','HOLD_OR_NOT_ACTIVE',session='INTERRUPTED')
 check_case('wrong-source','UNKNOWN',source='wrong')
 p,db=setup('permanent-hold');(p/'permanent-hold.json').touch()
 ck(G.ready('sol',db,'synthetic','SYNTHETIC',p/'results',p,True)=='HOLD')
 p,db=setup('stale-active-db')
 ck(G.ready('sol',db,'synthetic','SYNTHETIC',p/'results',p,False)=='NOT_READY')
 p,db=setup('unknown-schema')
 with sqlite3.connect(db) as d:d.execute('DROP TABLE sessions')
 ck(G.ready('sol',db,'synthetic','SYNTHETIC',p/'results',p,True)=='UNKNOWN')
 out={'status':'PASS_SYNTHETIC_MATURE_SEGMENT_TIMER_GATE_ONLY','checks':N,'actual_source_db_reads':0,'raw_fields_read':0,'market_requests':0,'market_values_output':0,'economic_values_output':0,'data_hashes_output':0,'real_orders':0,'timer_installed':False,'services_changed':False}
 with (R/'controls-technical.json').open('x') as f:json.dump(out,f,sort_keys=True);f.write('\n')
 print(json.dumps(out,sort_keys=True))
if __name__=='__main__':main()
