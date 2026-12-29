"""Independent first 60 witnessed shared arrivals per continuous segment.
Adapted from fixed bounded-spot-r2/independent-partial.py; private computations only.
No requests, source execution, or raw/economic outputs to stdout.
"""
import os,json,hashlib,sqlite3,sys,stat,ast
from pathlib import Path
from fractions import Fraction as Q
R=Path(__file__).resolve().parent;BASE=R.parent
OLD=BASE/'bounded-spot-r2/independent-partial.py'
PIN='496bd501df57c43e20c7c382bae0ce051e3b4fff31983dba0d59b56d0f4a7034'
SEEDS=Path('/home/northstarlab/df-fr-wide-shadow-seeds-20261229-private/candidate-seeds.json')
SEED_PIN='029cc1099e93a69741486885f02f0e3258c87ff64c81d7ec5548dd793634c902'
SOL=BASE/'spot-service-r2/live.sqlite'
LANE_ROOT=BASE/'spot-parameterized-r1/lane-01'
N=0
def ck(x):
 global N
 if not x:raise AssertionError('PRIVATE_TECH_CHECK')
 N+=1
def codehash(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def calc(ast,f):
 if ast[0]=='term':return ast[2] if ast[1]=='b' else Q(0) if ast[2]=='0' else f[ast[2]]
 if ast[0]=='and':return calc(ast[1],f) and calc(ast[2],f)
 if ast[0]=='gt':return calc(ast[1],f)>calc(ast[2],f)
 if ast[0]=='lt':return calc(ast[1],f)<calc(ast[2],f)
 raise AssertionError('AST')
def close(a,b,tol=Q(1,10**35)):
 return abs(a-b)<=tol*max(Q(1),abs(b))
def pinned():
 ck(codehash(OLD)==PIN and codehash(SEEDS)==SEED_PIN)
 # Confirm the reused independent interpreter and tolerance are byte-AST equal
 # to the prior audit (do not import it: that script has a top-level main()).
 def funcs(p):
  return {x.name:ast.dump(x,include_attributes=False) for x in ast.parse(p.read_text()).body if isinstance(x,ast.FunctionDef)}
 a=funcs(OLD);b=funcs(Path(__file__))
 ck(a['calc']==b['calc'] and a['close']==b['close'])
def private(path):
 ck(path.is_file() and not path.is_symlink() and stat.S_IMODE(path.stat().st_mode)==0o600)
 return json.loads(path.read_bytes())
def exclusive(path,obj):
 with path.open('x') as f:json.dump(obj,f,sort_keys=True,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
 fd=os.open(path.parent,os.O_DIRECTORY)
 try:os.fsync(fd)
 finally:os.close(fd)
 ck(stat.S_IMODE(path.stat().st_mode)==0o600)
def source_for(role):
 if role=='sol':return SOL,'wss://data-stream.binance.vision:443/ws/solusdt@kline_1m','ARRIVAL_REFERENCE_LOCAL_SOURCE_ONLY'
 if role=='lane01':
  q=private(LANE_ROOT/'binding.private.json')
  ck(q['scope']=='ARRIVAL_REFERENCE_LOCAL_SOURCE_ONLY' and q['identity']['product']=='SPOT' and q['identity']['base_asset'] not in ('BTC','ETH','SOL'))
  return LANE_ROOT/'live.sqlite',q['source'],q['scope']
 raise ValueError('ROLE')
def snapshot(p,source,scope,active,role,reserve_root=None):
 ck(p.is_file() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o600)
 # Avoid immutable=1 on a live SQLite DB. One short read transaction holds
 # the consistent identity/segment/rows/state snapshot; economics is outside.
 with sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True,timeout=5) as db:
  db.execute('PRAGMA query_only=ON');db.execute('BEGIN')
  ck(db.execute('PRAGMA application_id').fetchone()==(0x4446524a,))
  m=db.execute('SELECT scope,source FROM meta WHERE singleton=1').fetchone();ck(m==(scope,source))
  last=db.execute('SELECT generation,segment,state,last_index FROM segments ORDER BY segment DESC LIMIT 1').fetchone()
  if last is None:return None,'WAIT_NO_SEGMENT'
  g,s,state,n=last
  if active and state!='ACTIVE':return None,'HOLD_NO_ACTIVE_CONTINUOUS_SEGMENT'
  if n<60:return None,'WAIT_CURRENT_SEGMENT_LT60'
  counts=db.execute('SELECT count(*),count(witness_mono) FROM observations WHERE generation=? AND segment=? AND record_index<=60',(g,s)).fetchone()
  if counts!=(60,60):return None,'WAIT_PREFIX_WITNESS_INCOMPLETE'
  if reserve_root:
   reserve=reserve_root/(role+'-segment-'+str(s)+'-reservation.json')
   if reserve.exists():return None,'ALREADY_RESERVED_NO_REPEAT'
   exclusive(reserve,{'status':'ONE_PREFIX_AUDIT_RESERVED','scope':role,'segment_ordinal':s,'market_values_output':0})
  rows=db.execute('SELECT seq,open_ms,event_ms,generation,segment,record_index,received_mono,bar,envelope,receipt,witness_mono FROM observations WHERE generation=? AND segment=? AND record_index<=60 ORDER BY record_index',(g,s)).fetchall()
  terminal=db.execute('SELECT consumer_state FROM segments WHERE segment=?',(s,)).fetchone()[0] if n==60 else None
  db.rollback()
 return {'generation':g,'segment':s,'rows':rows,'terminal':terminal,'snapshot_last_index':n},'READY'
def audit(snap):
 seeds=json.loads(SEEDS.read_bytes())['rows'];asts={r['native_candidate_id']:r['ast'] for r in seeds};labels={r['native_candidate_id']:r['label'] for r in seeds}
 ck(len(asts)==12 and len(labels)==12 and 'cash' in labels.values() and 'long' in labels.values())
 fees=('0','1/400');book={(i,f):(Q(0),Q(1),0) for i in asts for f in fees};exact=dict(book)
 metrics={k:{'turn':Q(0),'fee_turn':Q(0),'returns':[],'wealth_path':[Q(1)]} for k in book}
 window=[];targets={};prev=None;steps=0;fields=0;g=snap['generation'];s=snap['segment'];rows=snap['rows']
 ck(len(rows)==60)
 for ix,rec in enumerate(rows,1):
  seq,o,e,gn,sg,j,m,br,er,rr,w=rec;k=json.loads(br);env=json.loads(er);r=json.loads(rr);wire=json.loads(env['wire_text'])
  ck(j==ix and gn==g and sg==s and type(w) is int and w>m)
  ck(wire==env['payload'] and wire['k']==k and k['x'] is True and k['i']=='1m' and k['t']==o and k['T']==o+59999 and e==wire['E']>=k['T'] and env['received_mono_ns']==m)
  if prev:ck(o==prev[0]+60000 and e>prev[1] and m>prev[2] and seq>prev[3])
  op,cl=Q(k['o']),Q(k['c']);window.append((op,cl))
  ck(r['record_index']==ix and r['real_orders']==0 and r['virtual_fills'] is False and r['decision_eligible'] is False and r['formal_qualification']=='NOT_EVALUATED')
  if ix>=6:
   fs={'body':cl-op,'delta1':cl-window[-2][1],'delta5':cl-window[-6][1]}
   targets[ix]={i:Q(1,4) if calc(a,fs) else Q(0) for i,a in asts.items()}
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
    gotw=Q(u['wealth']);gotd=Q(u['weights'][0]);ck(Q(u['target'])==risk)
    ck(close(Q(u['net']),factor-1) and close(Q(u['turn']),turn) and close(gotd,dr) and sum(map(Q,u['weights']))==1 and close(gotw,wealth*factor))
    ed,ew,ec=exact[key];et=2*abs(risk-ed);ef=(1-fee*et)*gross
    exact[key]=(dr,ew*ef,ec+1);ck(close(gotw,ew*ef))
    recm=metrics[key];recm['turn']+=et;recm['fee_turn']+=fee*et;recm['returns'].append(ef-1);recm['wealth_path'].append(ew*ef)
    book[key]=(gotd,gotw,count+1);steps+=1;fields+=6
  prev=(o,e,w,seq)
 terminal_verified=False
 if snap['terminal'] is not None:
  state=json.loads(snap['terminal'])
  ck(state['received']==60 and state['reference_intervals']==53 and state['decision_eligible'] is False)
  for key,(dr,wealth,updates) in book.items():
   z=state['book'][key[0]][key[1]]
   ck(Q(z['weights'][0])==dr and Q(z['wealth'])==wealth and z['updates']==updates==53)
  terminal_verified=True
 ck(steps==1272 and fields==7632)
 score=[]
 for key,rec in metrics.items():
  vals=rec['returns'];ck(len(vals)==53)
  path=rec['wealth_path'];peak=Q(1);dd=Q(0)
  for w in path:peak=max(peak,w);dd=max(dd,1-w/peak)
  mean=sum(vals,Q(0))/len(vals);var=sum((x-mean)**2 for x in vals)/(len(vals)-1)
  score.append({'candidate_label':labels[key[0]],'fee_assumption':key[1],'reference_intervals':len(vals),'net_reference_return':str(path[-1]-1),'maximum_reference_drawdown':str(dd),'sample_interval_return_variance':str(var),'sum_target_turnover':str(rec['turn']),'sum_fee_times_turnover':str(rec['fee_turn']),'note':'Reference target-weight arithmetic; no actual fills, monetary fees, annualization or independent sample claims.'})
 return terminal_verified,steps,fields,score
def actual(role):
 pinned();p,source,scope=source_for(role)
 outroot=R/'private-results';outroot.mkdir(mode=0o700,exist_ok=True)
 ck(stat.S_IMODE(outroot.stat().st_mode)==0o700 and not outroot.is_symlink())
 snap,reason=snapshot(p,source,scope,True,role,outroot)
 if snap is None:
  print(json.dumps({'status':reason,'scope':role,'market_values_output':0}));return
 tv,steps,fields,score=audit(snap)
 s=snap['segment']
 exclusive(outroot/(role+'-segment-'+str(s)+'-private-scorecard.json'),{'status':'PRIVATE_REFERENCE_SCORECARD_ONLY','scope':role,'segment_ordinal':s,'common_closed':60,'shared_reference_intervals':53,'source_absolute_clock':'HOLD','data_economic_publication':'LOCAL_PRIVATE_ONLY','scores':score})
 tech={'status':'PASS_FIRST60_INDEPENDENT_REFERENCE_PREFIX_ONLY','scope':role,'checks':N,'common_closed':60,'witnesses':60,'shared_reference_intervals':53,'candidate_structures':12,'fee_assumptions':2,'reference_steps':steps,'independent_arithmetic_fields':fields,'terminal_state_parity':tv,'actual_fills':0,'real_orders':0,'absolute_cross_clock':'HOLD','formal_qualification':'NOT_EVALUATED','market_values_output':0,'economic_values_output':0,'source_times_output':0,'data_hashes_output':0}
 exclusive(R/(role+'-segment-'+str(s)+'-technical.json'),tech);print(json.dumps(tech,sort_keys=True))
def controls():
 pinned()
 p=BASE/'bounded-spot-r2/r2-synthetic.sqlite'
 snap,reason=snapshot(p,'wss://data-stream.binance.vision:443/ws/solusdt@kline_1m','SYNTHETIC_CONTROL',False,'synthetic')
 ck(reason=='READY')
 tv,steps,fields,score=audit(snap);ck(tv and len(score)==24)
 p=BASE/'bounded-driver-r1/replay.sqlite'
 snap,reason=snapshot(p,'wss://data-stream.binance.vision:443/ws/solusdt@kline_1m','SYNTHETIC_CONTROL',False,'synthetic')
 ck(snap is None and reason=='WAIT_CURRENT_SEGMENT_LT60')
 # Active database can have advanced beyond the first fixed prefix.
 p=BASE/'systemd-control-r1/long-synthetic.sqlite'
 long,reason=snapshot(p,'wss://data-stream.binance.vision:443/ws/solusdt@kline_1m','SYNTHETIC_CONTROL',False,'synthetic')
 ck(reason=='READY' and long['snapshot_last_index']>60 and long['terminal'] is None)
 tv_long,st_long,f_long,sc_long=audit(long);ck(not tv_long and st_long==steps and f_long==fields and len(sc_long)==24)
 # A synthetic copy with a missing 60th witness is never reserved/read as mature.
 import shutil
 p=R/'missing-witness-synthetic.sqlite';shutil.copy2(BASE/'bounded-spot-r2/r2-synthetic.sqlite',p)
 with sqlite3.connect(p) as d:d.execute('UPDATE observations SET witness_mono=NULL WHERE record_index=60')
 snap,reason=snapshot(p,'wss://data-stream.binance.vision:443/ws/solusdt@kline_1m','SYNTHETIC_CONTROL',False,'synthetic')
 ck(snap is None and reason=='WAIT_PREFIX_WITNESS_INCOMPLETE')
 out={'status':'PASS_MATURE_REFERENCE_PREFIX_SYNTHETIC_READBACK_ONLY','checks':N,'shared_closed':60,'shared_reference_intervals':53,'candidate_structures':12,'fee_assumptions':2,'reference_steps':steps,'independent_arithmetic_fields':fields,'terminal_state_parity':tv,'immature_refused':True,'missing_witness_refused':True,'longer_prefix_only_parity':True,'actual_source_db_reads':0,'market_values_output':0,'economic_values_output':0,'data_hashes_output':0,'real_orders':0,'market_requests':0,'formal_qualification':'NOT_EVALUATED'}
 exclusive(R/'controls-technical.json',out);print(json.dumps(out,sort_keys=True))
if __name__=='__main__':
 os.umask(0o077)
 try:
  if sys.argv[1]=='controls':controls()
  elif sys.argv[1]=='actual':actual(sys.argv[2])
  else:raise ValueError()
 except Exception:
  print(json.dumps({'status':'HOLD_LOCAL_INDEPENDENT_RECALCULATION','checks':N,'market_values_output':0,'economic_values_output':0}));sys.exit(1)
