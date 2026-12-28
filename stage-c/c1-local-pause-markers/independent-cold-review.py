import sys, json, hashlib, sqlite3
from pathlib import Path
from fractions import Fraction
from collections import Counter
from datetime import datetime
p=Path(sys.argv[1])
parent=p.parent
def sha(x): return hashlib.sha256(x).hexdigest()
def digest(x): return sha(x.read_bytes())
def canonical(x): return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False)
n=0
def eq(a,b):
 global n
 n+=1
 assert a==b,(n,a,b)
a=json.loads((p/'actual.json').read_bytes())
eq(digest(p/'actual.json'),'4bbc493b9ee37c9cf4a7c364bde1da35a7b43699b3f8860a03c56d06de83799b')
eq((p/'actual.json').read_bytes(),(parent/'actual.stdout').read_bytes())
eq((parent/'actual.stderr').read_bytes(),b'')
eq((parent/'actual.exit').read_text().strip(),'0')
eq(a['check_count'],45)
eq(a['status'],'PASS_SCOPED_C1_ARTIFICIAL_LOCAL_PAUSE_MARKERS')
eq(len(a['calls']),21)
eq(Counter(x['exit'] for x in a['calls']),{0:19,2:2})
eq(a['new_tables'],0)
for k,v in {'actual_account_risk':'UNKNOWN','actual_external_control':'NOT_RUN','real_funds':False,'real_orders':0,'external_dispatches':0,'owner_identity_verified':False,'real_execution_authorized':False}.items(): eq(a[k],v)
for rel,h in a['source_pins'].items(): eq(digest(p/'source'/rel),h)
eq(digest(parent/'candidate/c1_pause_trial.py'),'d4dbf59f1d8b1b1791906dd8062ce71e5c321f190c9433533c3497f4342c449a')
eq(digest(parent/'candidate/fixture-source-bundle.json'),'848f42fc9636653146bf8930fa98ca58b9fab5f96319f5d65c0d09add69bb7c9')
calls={}
prev=None
for c in a['calls']:
 label=c['label']; eq(label in calls,False); calls[label]=c['result']
 eq(json.loads((p/(label+'.receipt')).read_bytes()),c)
 start=datetime.fromisoformat(c['started_utc']); end=datetime.fromisoformat(c['finished_utc'])
 eq(start<=end,True)
 if prev: eq(prev<=start,True)
 prev=end
 for ext in ['stdout','stderr']:
  raw=(p/(label+'.'+ext)).read_bytes();eq(len(raw),c[ext+'_bytes']);eq(sha(raw),c[ext+'_sha256'])
  if ext=='stdout':eq(json.loads(raw),c['result'])
  else:eq(raw,b'')
 for k,v in {'external_dispatches':0,'external_stop_confirmation':'UNKNOWN','real_execution_authorized':False,'real_funds':False,'real_orders':0,'owner_identity_verified':False}.items():
  if k in c['result']:eq(c['result'][k],v)
for label in ['conflict-pause','premature-cancel-refused']:eq(calls[label]['status'],'REFUSED')
for label in ['replay-pause','replay-late-partial']:eq(calls[label]['status'],'REPLAY_NO_NEW_EFFECT')
for label in ['risk-known-paused','risk-final-paused']:
 eq(calls[label]['numeric_without_pause'],'ACCEPTED_MOCK');eq(calls[label]['actual_local_gate'],'REFUSED_STOPPED');eq(calls[label]['hypothetical_only'],True)
statuses=[
 ('known-before-pause',1000,0,3,False,False,False,0,2,1,4),
 ('after-pause-reopened',1000,0,3,True,False,False,0,3,1,4),
 ('after-stop-marker',1000,0,3,True,True,False,0,4,1,4),
 ('ack-missing-still-reserved',1000,0,3,True,True,True,0,6,1,4),
 ('late-fact-while-paused',949,2,1,True,True,True,1,7,2,9),
 ('confirm-remainder-only',949,2,0,True,True,False,1,8,2,9),
 ('final-reopened',949,2,0,True,True,False,1,9,2,9)]
for label,cash,hold,rem,pause,stop,unresolved,fee,nfacts,nevent,npost in statuses:
 r=calls[label]
 for k,v in {'cash_paper_ticks':cash,'holding_coupon_ticks':hold,'remaining_coupon_ticks':rem,'reserve_paper_ticks':26*rem,'nominal_available_paper_ticks':cash-26*rem,'local_pause_requested':pause,'local_stop_requested':stop,'unresolved_cancel_or_remainder':unresolved,'fee_paper_ticks':fee,'source_facts':nfacts,'ledger_events':nevent,'posting_rows':npost,'new_risk_authorized':False,'actual_account_risk':'UNKNOWN','actual_source_fact_time':'UNKNOWN','balanced_by_unit':{'COUPON':0,'PAPER':0,'STAMP':0}}.items():eq(r[k],v)
posts=[('L01',0,'origin','PAPER',-1000),('L01',1,'wallet','PAPER',1000),('L01',2,'origin','COUPON',-6),('L01',3,'storage','COUPON',6),('L02',0,'storage','COUPON',-2),('L02',1,'wallet','COUPON',2),('L02',2,'wallet','PAPER',-51),('L02',3,'storage','PAPER',50),('L02',4,'fee-sink','PAPER',1)]
kinds=['opening','known_preexisting_reservation','pause_requested','stop_requested','risk_probe','cancel_ack_absent','confirmed_late_partial','confirmed_cancel','risk_probe']
fact_labels=['opening','preexisting-reservation','pause-request','stop-request','risk-known-paused','cancel-ack-absent','late-partial','confirmed-cancel','risk-final-paused']
for name,h,nf,np in [('pause-effect.sqlite','ee5bc2975119cf472495db0921035e4879067b26fa9c5733e139017ed718ee62',9,9),('pause-state.sqlite','b6d59f8908b7eef43cc859882c1e6984569e4cb8c102c34ccef4bd5d66735e90',3,4)]:
 f=p/name;eq(digest(f),h)
 c=sqlite3.connect(f.as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=on')
 eq(c.execute('pragma integrity_check').fetchall(),[('ok',)])
 eq(c.execute('pragma foreign_key_check').fetchall(),[])
 eq(c.execute('pragma application_id').fetchone()[0],0x44464350)
 eq(c.execute('pragma user_version').fetchone()[0],1)
 eq(set(r[0] for r in c.execute("select name from sqlite_master where type='table'")),{'events','postings','balances','source_facts'})
 got=c.execute('select * from postings order by event_id,ordinal').fetchall();eq(got,posts[:np])
 sums=Counter(); evhash={}
 for eid,ord,acct,unit,delta in got:sums[(acct,unit)]+=delta
 for acct,unit,amount in c.execute('select * from balances'):eq(amount,sums[(acct,unit)])
 for unit in ['COUPON','PAPER','STAMP']:eq(sum(v for (ac,u),v in sums.items() if u==unit),0)
 er=c.execute('select * from events order by seq').fetchall();eq(len(er),1 if nf==3 else 2)
 for i,(seq,eid,payload,ph,receipt,reverse) in enumerate(er,1):
  eq(seq,i);eq(eid,'L%02d'%i);eq(reverse,None);d=json.loads(payload);eq(canonical(d),payload);eq(sha(payload.encode()),ph);evhash[eid]=ph
  for j,o in enumerate(d['postings']):
   ticks=Fraction(o['amount'])*{'PAPER':100,'COUPON':1000,'STAMP':10000}[o['unit']] *(-1 if o['side']=='debit' else 1)
   eq((eid,j,o['account'],o['unit'],ticks),next(t for t in got if t[:2]==(eid,j)))
  rr=json.loads(receipt);eq(canonical(rr),receipt);eq(rr['event_id'],eid);eq(rr['posting_count'],len(d['postings']));eq(rr['real_orders'],0)
 fr=c.execute('select * from source_facts order by seq').fetchall();eq(len(fr),nf)
 for i,(seq,sid,payload,ph,receipt,link) in enumerate(fr,1):
  eq(seq,i);eq(sid,'P%02d'%i);d=json.loads(payload);r=json.loads(receipt)
  eq(canonical(d),payload);eq(canonical(r),receipt);eq(sha(payload.encode()),ph);eq(d['id'],sid);eq(d['kind'],kinds[i-1]);eq(r,calls[fact_labels[i-1]])
  expected='L01' if i==1 else 'L02' if i==7 else None
  eq(link,expected);eq(d['target_event'],expected);eq(d['target_sha256'],evhash.get(expected));eq(r['linked_event'],expected)
  eq(d['responsibility_version'],'FIXED_ARTIFICIAL_V1' if i==2 or i>=5 else None)
  eq(d['reservation_ref'],'P02' if i>=5 else None)
  eq(d['actor'],'SYNTHETIC_OWNER_REQUEST_NOT_AUTHENTICATED' if i in (3,4) else 'FIXED_ARTIFICIAL_SOURCE')
  eq((d['quantity'],d['fee']),[(None,None),(3,0),(None,None),(None,None),(1,0),(None,None),(2,1),(1,0),(1,0)][i-1])
  eq({'id':sid,'payload':d,'payload_sha256':ph,'receipt':r},a['source_facts'][i-1])
  eq([sid,link],a['links'][i-1])
 c.close();eq(digest(f),h)
all_sums=Counter()
for _,_,acct,unit,delta in posts: all_sums[(acct,unit)]+=delta
eq(a['postings'],[list(x) for x in posts]);eq(a['balances'],[list(x) for x in sorted((ac,u,v) for (ac,u),v in all_sums.items() if v)])
eq(a['final_readonly'],calls['final-reopened'])
print(json.dumps({'status':'PASS_SCOPED','checks':n,'failures':0,'processes':21,'closed_databases':2,'no_reexecution':True,'external_control':'NOT_RUN','actual_account_risk':'UNKNOWN','final_cash':949,'final_holding':2,'final_reserve':0,'local_pause':True,'local_stop_marker':True},sort_keys=True))
