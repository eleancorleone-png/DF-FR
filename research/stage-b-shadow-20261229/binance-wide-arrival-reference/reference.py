"""Pure private arrival-ordered reference calculations. No network/order interface."""
import os,sys,json,math,stat,hashlib,importlib.util
from pathlib import Path
from fractions import Fraction as F
from decimal import Decimal,localcontext
from df_fr_runtime import typed_rank_contract as C,typed_rank_generator as G
R=Path(__file__).resolve().parent
S=Path('/home/northstarlab/df-fr-wide-shadow-seeds-20261229-private/candidate-seeds.json')
SPIN='029cc1099e93a69741486885f02f0e3258c87ff64c81d7ec5548dd793634c902'
K=Path('/home/northstarlab/df-fr-ket-monthly-declared-profile-20261229-private/prepared-r5/actual-run/venv/lib/python3.12/site-packages/df_fr_runtime/faber_kernel.py')
PINS={Path(C.__file__):'8e3400b1da165da973e1484edb79cac87fa8112c0f1619a77c6f9eafeef06baa',Path(G.__file__):'6f407641fe2fb2108a8ee7e3dc4abb977dd82281f7dd0ac212a798e4fef734ed',K:'8a08aee2f557e99db9123348bc79145bcfab5c2c6002e38c5757c64ebdab1697',S:SPIN}
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def private(p):
 assert p.is_file() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o600
 return p.read_bytes()
def exclusive(name,obj):
 p=R/name
 with p.open('x') as f:json.dump(obj,f,sort_keys=True,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
 fd=os.open(R,os.O_DIRECTORY);os.fsync(fd);os.close(fd)
 assert stat.S_IMODE(p.stat().st_mode)==0o600
def seed_rows():
 assert all(p.is_file() and not p.is_symlink() and h(p)==expected for p,expected in PINS.items())
 o=json.loads(S.read_bytes());assert o['grammar']=='M12_S0_TYPED_BOOL_V1';rows=o['rows']
 assert len(rows)==12 and len({r['native_candidate_id'] for r in rows})==12
 for r in rows:
  a=r['ast'];assert C.ast_count(a)==G.validate_ast(a) and C.astid(a)==G.contentid(a)==r['native_candidate_id']
  def safe(x):
   if x[0]=='term':assert x[1]=='b' or x[2] in ('body','delta1','delta5','0')
   else:
    assert x[0] in ('gt','lt','and');[safe(y) for y in x[1:]]
  safe(a)
 return rows
def bar(row):
 o=json.loads(row['wire_text']);assert o==row['payload'];k=o['k']
 assert o['e']=='kline' and o['s']==k['s']=='SOLUSDT' and k['i']=='1m' and k['x'] is True
 a,b,e=k['t'],k['T'],o['E'];assert all(type(x) is int for x in (a,b,e)) and a%60000==0 and b-a==59999 and e>=b
 assert (a,b,e,b+1)==(row['open_ms'],row['close_inclusive_ms'],row['event_ms'],row['end_exclusive_ms'])
 v={x:Decimal(k[x]) for x in ('o','h','l','c','v','q')};assert all(y.is_finite() and y>=0 for y in v.values()) and 0<v['l']<=min(v['o'],v['c'])<=max(v['o'],v['c'])<=v['h']
 assert all(len(k[x])<=64 for x in ('o','h','l','c','v','q'))
 return a,e,v['o'],v['c']
def validated(rows):
 assert 6<=len(rows)<=12 and [r['record_index'] for r in rows]==list(range(1,len(rows)+1))
 labels=[bar(r) for r in rows]
 assert all(type(r['received_mono_ns']) is int and type(r['connected_mono_ns']) is int and r['connected_mono_ns']==rows[0]['connected_mono_ns'] and r['received_mono_ns']>r['connected_mono_ns'] for r in rows)
 assert all(labels[i+1][0]==labels[i][0]+60000 and labels[i+1][1]>labels[i][1] and rows[i+1]['received_mono_ns']>rows[i]['received_mono_ns'] for i in range(len(rows)-1))
 return labels
def signal_targets(closed_rows):
 assert 6<=len(closed_rows)<=10
 labels=validated(closed_rows)
 with localcontext() as ctx:
  ctx.prec=150
  i=len(labels)-1;c=labels[i][3];f={'body':c-labels[i][2],'delta1':c-labels[i-1][3],'delta5':c-labels[i-5][3]}
  out=[]
  for r in seed_rows():
   value=G.evaluate(r['ast'],f);assert type(value) is bool
   out.append({'candidate_id':r['native_candidate_id'],'target':'1/4' if value else '0'})
 return out
def decision_targets(rows,ds,cs):
 assert len(rows)==12 and len(ds)==len(cs)==5
 for i,d,c in zip(range(6,11),ds,cs):
  m=rows[i-1]['received_mono_ns'];mnext=rows[i]['received_mono_ns']
  assert set(d)=={'schema','scope','after_record_index','prior_receive_mono_ns','decisions','decision_mono_ns','real_orders','virtual_fills'}
  assert d['schema']=='DF-FR.ARRIVAL.WIDE.TARGET.DECISION.v1' and d['scope']=='ARRIVAL_WIDE_REFERENCE_ONLY' and d['after_record_index']==i and d['prior_receive_mono_ns']==m and d['real_orders']==0 and d['virtual_fills'] is False and d['decisions']==signal_targets(rows[:i])
  assert set(c)=={'schema','after_record_index','prior_receive_mono_ns','decision_mono_ns','decision_committed_mono_ns'}
  assert c['schema']=='DF-FR.ARRIVAL.WIDE.TARGET.COMMIT.v1' and c['after_record_index']==i and c['prior_receive_mono_ns']==m and c['decision_mono_ns']==d['decision_mono_ns']
  assert all(type(x) is int for x in (m,d['decision_mono_ns'],c['decision_committed_mono_ns'],mnext)) and m<d['decision_mono_ns']<c['decision_committed_mono_ns']<mnext
 return [d['decisions'] for d in ds]
def reference_ledger(rows,ds,cs):
 labels=validated(rows);ts=decision_targets(rows,ds,cs)
 s=importlib.util.spec_from_file_location('pinned_faber',K);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
 accounts=seed_rows();book={};checks=0
 for c in accounts:
  id=c['native_candidate_id']
  for fee in (F(0),F(25,10000)):
   prev=[0.,1.];prev_q=[F(0),F(1)];wealth=1.;wealth_q=F(1);steps=[]
   for j,t in enumerate(ts):
    risk=F(next(x['target'] for x in t if x['candidate_id']==id));assert 0<=risk<=F(1,4)
    w=[risk,1-risk];ret=F(labels[7+j][3])/F(labels[6+j][3])-1;rr=[ret,F(0)]
    a,b,d=m.step(list(map(float,w)),prev,list(map(float,rr)),float(fee))
    g=sum(x*y for x,y in zip(w,rr));et=sum(abs(x-y) for x,y in zip(w,prev_q));er=(1-fee*et)*(1+g)-1;ed=[x*(1+y)/(1+g) for x,y in zip(w,rr)]
    wealth*=1+a;wealth_q*=1+er
    for x,y in [(a,er),(b,et),*zip(d,ed),(wealth,wealth_q)]:
     assert math.isfinite(x) and math.isclose(x,float(y),rel_tol=1e-11,abs_tol=1e-12);checks+=1
    assert er>-1 and wealth_q>0 and min(ed)>=0 and sum(ed)==1 and 0<=et<=2;checks+=1
    steps.append({'decision_after_record':6+j,'reference_start_record':7+j,'reference_end_record':8+j,'target':str(risk),'reference_return':str(ret),'net_reference_return':str(er),'gross_l1':str(et),'next_weights':list(map(str,ed)),'wealth':str(wealth_q)})
    prev=d;prev_q=ed
   book[id+'|'+str(fee)]={'candidate_id':id,'hypothetical_fee':str(fee),'steps':steps}
 return book,checks
def main():
 p=json.loads(private(R/'protocol.json'));lock=json.loads(private(R/'lock.json'))
 assert lock['protocol_sha256']==h(R/'protocol.json') and lock['code_sha256']==h(Path(__file__)) and p['seed_sha256']==SPIN
 receipt=json.loads(private(R/'capture-technical-receipt.json'))
 assert receipt['status']=='PASS_LOCAL_TWELVE_ARRIVAL_WIDE_REFERENCE_ONLY' and receipt['closed_records']==12 and receipt['decision_records']==5 and all(receipt[x] is True for x in ('local_private_readback_verified','decision_persisted','decision_order_verified','source_intra_clock_verified','monotonic_arrival_order_verified')) and receipt['real_orders']==0 and receipt['virtual_fills'] is False and receipt['absolute_cross_clock_qualification']=='HOLD'
 rows=[json.loads(x) for x in private(R/'closed.private.jsonl').splitlines()]
 ds=[json.loads(private(R/f'decision-{i:02}.private.json')) for i in range(6,11)]
 cs=[json.loads(private(R/f'decision-{i:02}-commit.private.json')) for i in range(6,11)]
 book,n=reference_ledger(rows,ds,cs)
 private_result={'scope':p['scope'],'rows':rows,'decisions':ds,'commits':cs,'book':book,'real_orders':0,'virtual_fills':False,'formal_qualification':'NOT_EVALUATED'}
 exclusive('reference-ledger.private.json',private_result);assert json.loads(private(R/'reference-ledger.private.json'))==private_result
 return {'status':'PASS_LOCAL_WIDE_ARRIVAL_REFERENCE_ONLY_ABSOLUTE_CLOCK_HOLD','closed_records':12,'candidates':12,'decision_records':5,'reference_intervals':5,'fee_arms':2,'reference_account_paths':len(book),'arithmetic_checks':n,'private_readback':True,'source_clock_verified':False,'decision_eligible':False,'economic_scoring':False,'formal_qualification':'NOT_EVALUATED','real_orders':0,'virtual_fills':0,'raw_values_output':0,'economic_values_output':0,'derived_hashes_output':0}
def run_once():
 os.umask(0o077);sys.dont_write_bytecode=True
 try:out=main()
 except Exception:out={'status':'HOLD_LOCAL_WIDE_REFERENCE','raw_values_output':0,'economic_values_output':0,'derived_hashes_output':0,'real_orders':0,'virtual_fills':0,'decision_eligible':False}
 exclusive('reference-technical.json',out);print(json.dumps(out,sort_keys=True));return out
if __name__=='__main__':run_once()
