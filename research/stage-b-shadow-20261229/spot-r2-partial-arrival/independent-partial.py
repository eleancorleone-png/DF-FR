import json,hashlib,sqlite3,sys
from pathlib import Path
from fractions import Fraction as Q
R=Path(__file__).parent
n=0
def ck(x):
 global n
 if not x:raise AssertionError('PRIVATE_TECH_CHECK')
 n+=1
def read(f):return json.loads((R/f).read_bytes())
def calc(ast,f):
 if ast[0]=='term':return ast[2] if ast[1]=='b' else Q(0) if ast[2]=='0' else f[ast[2]]
 if ast[0]=='and':return calc(ast[1],f) and calc(ast[2],f)
 if ast[0]=='gt':return calc(ast[1],f)>calc(ast[2],f)
 if ast[0]=='lt':return calc(ast[1],f)<calc(ast[2],f)
 raise AssertionError('AST')
def close(a,b,tol=Q(1,10**35)):
 return abs(a-b)<=tol*max(Q(1),abs(b))
def main():
 l=read('prelock.json');t=read('run-technical.json')
 ck(all(hashlib.sha256(Path(k).read_bytes()).hexdigest()==v for k,v in l['code_pins'].items()))
 ck(t['status']=='HOLD_SOURCE_FAILURE_NO_RETRY' and t['connection_attempts']==1 and t['absolute_cross_clock_qualification']=='HOLD')
 ck(t['virtual_fills']==t['real_orders']==t['raw_market_values_output']==t['economic_values_output']==0)
 ck(not Path('/proc/367').exists())
 p=R/'live.sqlite'
 seeds=json.loads(Path('/home/northstarlab/df-fr-wide-shadow-seeds-20261229-private/candidate-seeds.json').read_bytes())['rows']
 asts={r['native_candidate_id']:r['ast'] for r in seeds}
 fees=('0','1/400')
 book={(i,f):(Q(0),Q(1),0) for i in asts for f in fees};exact=dict(book)
 window=[];targets={};prev=None;steps=0;fields=0
 with sqlite3.connect(p.as_uri()+'?mode=ro&immutable=1',uri=True) as db:
  ck(db.execute('pragma integrity_check').fetchone()==('ok',) and not db.execute('pragma foreign_key_check').fetchall())
  ck(db.execute("select count(*),sum(state='ACTIVE') from sessions").fetchone()==(1,0))
  rows=db.execute('select seq,open_ms,event_ms,generation,segment,record_index,received_mono,bar,envelope,receipt,witness_mono from observations order by seq').fetchall()
  ck(len(rows)==37)
  for ix,rec in enumerate(rows,1):
   seq,o,e,g,s,j,m,br,er,rr,w=rec;k=json.loads(br);env=json.loads(er);r=json.loads(rr);wire=json.loads(env['wire_text'])
   ck(seq==ix==j and g==s==1 and type(w) is int and w>m)
   ck(wire==env['payload'] and wire['k']==k and k['x'] is True and k['i']=='1m' and k['t']==o and k['T']==o+59999 and e==wire['E']>=k['T'] and env['received_mono_ns']==m)
   if prev:ck(o==prev[0]+60000 and e>prev[1] and m>prev[2])
   op,cl=Q(k['o']),Q(k['c']);window.append((op,cl))
   ck(r['record_index']==ix and r['real_orders']==0 and r['virtual_fills'] is False and r['decision_eligible'] is False and r['formal_qualification']=='NOT_EVALUATED')
   if ix>=6:
    fs={'body':cl-op,'delta1':cl-window[-2][1],'delta5':cl-window[-6][1]}
    targets[ix]={i:Q(1,4) if calc(ast,fs) else Q(0) for i,ast in asts.items()}
    ck(r['decision']['decision_after_record']==ix and {i:Q(v) for i,v in r['decision']['targets'].items()}==targets[ix])
   else:ck(r['decision'] is None)
   upd=r['reference_updates']
   if ix<8:ck(not upd and r['arithmetic_checks']==0)
   else:
    ck(len(upd)==24 and r['arithmetic_checks']==144)
    ck(len({(u['candidate_id'],u['fee']) for u in upd})==24)
    ratio=cl/window[-2][1]
    for u in upd:
     key=(u['candidate_id'],u['fee']);old,wealth,count=book[key];risk=targets[ix-2][key[0]];fee=Q(key[1])
     gross=1-risk+risk*ratio;turn=2*abs(risk-old);factor=(1-fee*turn)*gross;dr=risk*ratio/gross
     gotw=Q(u['wealth']);gotd=Q(u['weights'][0])
     ck(Q(u['target'])==risk)
     ck(close(Q(u['net']),factor-1) and close(Q(u['turn']),turn) and close(gotd,dr) and sum(map(Q,u['weights']))==1 and close(gotw,wealth*factor))
     # Independent unlimited Fraction reference using prior unrounded drift.
     ed,ew,ec=exact[key];ef=(1-fee*2*abs(risk-ed))*gross
     exact[key]=(dr,ew*ef,ec+1);ck(close(gotw,ew*ef))
     book[key]=(gotd,gotw,count+1);steps+=1;fields+=6
   prev=(o,e,w)
  state=json.loads(db.execute('select consumer_state from segments').fetchone()[0])
  ck(state['received']==37 and state['reference_intervals']==30 and state['decision_eligible'] is False)
  for key,(dr,wealth,updates) in book.items():
   s=state['book'][key[0]][key[1]]
   ck(Q(s['weights'][0])==dr and Q(s['wealth'])==wealth and s['updates']==updates==30)
  quality=dict(db.execute('select name,n from quality'))
  ck(quality['received']==778 and quality['unclosed']==741 and quality['raw_cross_clock_fail']==740 and quality['witness_missing']==quality['gap']==quality['duplicate']==0)
 ck(steps==720 and fields==4320)
 out=dict(status='PASS_INDEPENDENT_READONLY_PARTIAL_HOLD',checks=n,closed=37,witnesses=37,reference_intervals=30,accounts=24,reference_steps=steps,independent_arithmetic_fields=fields,full_window_60='HOLD',unclosed_full_frame_counters='RECEIPT_AND_DB_COUNTERS_ONLY',market_requests=0,raw_market_values_output=0,economic_values_output=0,data_hashes_output=0,absolute_cross_clock='HOLD',real_orders=0,virtual_fills=0)
 (R/'independent-partial-receipt.json').write_text(json.dumps(out,sort_keys=True)+'\n')
 print(json.dumps(out,sort_keys=True))
try:main()
except Exception:print('LOCAL_INDEPENDENT_HOLD');sys.exit(1)
