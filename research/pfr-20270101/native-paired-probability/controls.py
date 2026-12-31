"""New synthetic-only fixtures, native warmup, advance_next, SQLite FULL and cold replay."""
import adapter,sidecar,analyzer,copy,json,time,tempfile,sqlite3
from pathlib import Path
n=0
def ck(v):
 global n
 assert v;n+=1
def reject(f):
 try:f()
 except (ValueError,KeyError):ck(True)
 else:raise AssertionError('EXPECTED_HOLD')
def strip(s):
 x=copy.deepcopy(s);x.pop('pfr01',None);return x
def strip_receipt(r):
 z=copy.deepcopy(r)
 if z['decision']:z['decision'].pop('pfr01')
 if z['settlement']:z['settlement'].pop('pfr01')
 return z
def event(r,i,rx):
 return {'source':'SYNTHETIC-PFR','session_id':'SYNTHETIC-PFR-1','record_index':i,'received_mono_ns':rx,'open_ms':60000*i,'event_ms':60000*i+60000,'prior_witness':None,**{k:str(r[k]) for k in ('open','high','low','close','base_qty')}}
def run(max_bars,actual_rows,partial=False):
 O=adapter.observer();m=adapter.consumer(max_bars);O.MAX_REFERENCE_BARS=max_bars;base=O.build_consumer(False)
 clock=time.monotonic_ns()-10**9;rs=m.r3.fixture(3031,max_bars)
 items=[{'event':event(r,i,clock+i*1000),'source_index':i+10,'seq':i+20,'witness':clock+i*1000+100} for i,r in enumerate(rs[:49],1)]
 # Existing preheat/causal bootstrap path. No user source or actual authorization.
 p=items[-1];cut=p['witness']+1
 with tempfile.TemporaryDirectory(dir=Path(__file__).parent,prefix='synthetic-') as name:
  d=Path(name);db=d/'native.sqlite';O.init_db(db);prior=None;bstate=None;rows=[]
  for i,r in enumerate(rs[49:actual_rows],50):
   rx=time.monotonic_ns();w=rx+1;item={'event':event(r,i,rx),'source_index':i+10,'seq':i+20,'witness':w}
   while time.monotonic_ns()<=w:pass
   if i==50:
    bb=O.fresh_bootstrap(items,item,cut);out=O.warmup(m,bb);bout=O.warmup(base,bb);bstate=O.obj(O.canon(bout['state']))
   else:
    out=O.advance_next(m,db,item);e=dict(item['event']);e['prior_witness']=prior;bout=base.advance(bstate,e);bstate=O.obj(O.canon(bout['state']))
   assert O.canon(strip(out['state']))==O.canon(bstate),(i,[k for k,v in strip(out['state']).items() if O.canon(v)!=O.canon(bstate[k])]);ck(True);ck(O.canon(strip_receipt(out['receipt']))==O.canon(bout['receipt']))
   prior=O.persist(db,item,out['state'],out['receipt']);row=O.previous(db)
   ck(row[-2]<row[-1]==prior and row[0]==i and row[3]<row[-2])
   state=O.obj(row[5]);receipt=O.obj(row[6]);rows.append((state,receipt))
   ck(state==O.obj(O.canon(out['state'])) and receipt==O.obj(O.canon(out['receipt'])))
   a=receipt['decision']['pfr01'];f=a['forecasts'];b=receipt['decision']['lock']
   ck(a['base_lock_id']==b['id'] and all(v['origin']==i and max(v['origins'])<=i-3 for v in f.values()))
   ck(a['id']==sidecar.identity(a,m.dig) and (a['selected'] is None or f[a['selected']]['eligible']))
   if i>=52:
    ss=receipt['settlement']['pfr01'];oldstate,oldreceipt=rows[-3];oldlock=oldreceipt['decision']['pfr01']
    ck(ss['id']==oldlock['id'] and ss['origin']==i-2 and set(ss['scores'])==set(oldlock['forecasts']))
    ck(all(v['origin']==i-2 for v in ss['scores'].values()))
    for cid,f in oldlock['forecasts'].items():
     ck(ss['scores'][cid]==m.pfr.score(f,i-2,receipt['settlement']['movement']))
   if i==50:
    # No retroactive witness/forecast: missing lock, changed id, bad chronology.
    bad=copy.deepcopy(state);bad['pfr01']['pending']['50']['id']='0'*64
    reject(lambda:sidecar.witness(bad,50,b['id'],prior,prior+100,m.dig))
    reject(lambda:sidecar.witness(copy.deepcopy(state),50,b['id'],prior,prior,m.dig))
    reject(lambda:sidecar.witness(copy.deepcopy(state),49,b['id'],prior,prior+100,m.dig))
  # cold dry-read only synthetic schema. No actual source paths reachable.
  q=sqlite3.connect(db.as_uri()+'?mode=ro',uri=True)
  records=q.execute('SELECT i,state,receipt,witness,witness_done FROM commits ORDER BY i').fetchall();allrows=q.execute('SELECT i,source_index,source_receive,source_witness,source_seq,state,receipt,witness,witness_done FROM commits ORDER BY i').fetchall();q.close()
  parsed=[(*x[:5],O.obj(x[5]),O.obj(x[6]),*x[7:]) for x in allrows]
  check=analyzer.prefix(parsed,module=m,terminal='HOLD' if partial else 'COMPLETE',expected_locks=max_bars-49);ck(check['status']==('PARTIAL_LOCAL_REFERENCE_ONLY' if partial else 'COMPLETE_LOCAL_REFERENCE_ONLY'))
  bad=copy.deepcopy(parsed);bad[0][6]['decision']['pfr01']['id']='0'*64;reject(lambda:analyzer.prefix(bad,module=m,terminal='HOLD',expected_locks=max_bars-49))
  reject(lambda:analyzer.prefix(parsed[:-1],module=m,terminal='COMPLETE',expected_locks=max_bars-49))
  ck(len(records)==actual_rows-49)
  report=sidecar.report(state,m.paired);ck(report['closed']==actual_rows-51 and report['pending']==2)
  ck(report['forecast_locked']>=report['forecast_mature'])
  # Reconstruct all arm compounded/turnover/risk metrics exclusively from native
  # committed receipts; witnesses and forecasts verified at their original lock.
  metric={k:m.paired.initial_metric() for k in (*sidecar.CONTROLS,sidecar.EXTRA)}
  paired_prefix=0
  for j,_,r,w,dn in records:
   rr=O.obj(r);ck(type(w)is int and w<dn)
   q=rr['settlement']
   if q is None:continue
   arms={**q['paired']['arms'],sidecar.EXTRA:q['pfr01']['arm']}
   if any(v is None for v in arms.values()):break
   paired_prefix+=1
   for k,v in arms.items():m.paired.metric_add(metric[k],v['net'],v['turn'],v['target'])
  ck(report['all_arm_paired_prefix']==paired_prefix and all(report['arms'][k]==m.paired.metric_summary(v) for k,v in metric.items()))
  # tamper and absent sidecar fail closed, not silently fall back to old report.
  fail=copy.deepcopy(state);fail['pfr01']['forecast_mature']+=1;reject(lambda:sidecar.report(fail,m.paired))
  reject(lambda:sidecar.report(strip(state),m.paired))
  return {'decision_locks':actual_rows-49,'mature':report['closed'],'pending':report['pending'],'forecast_locked':report['forecast_locked'],'forecast_mature':report['forecast_mature'],'forecast_mature_origins':report['forecast_mature_origins'],'status':'PARTIAL_SYNTHETIC_PREFIX' if partial else 'COMPLETE_SYNTHETIC'}
if __name__=='__main__':
 result={'complete_30':run(79,79),'partial_5':run(79,54,True),'extended_fixture_71':run(120,120)}
 print(json.dumps({'status':'PASS_PAIRED_PFR01_SYNTHETIC_ONLY','checks':n,'cases':result,'actual_reads':0,'actual_authorization':False,'actual_deployment':False,'economic_values_output':0,'formal_qualification':'NOT_EVALUATED'},sort_keys=True))
