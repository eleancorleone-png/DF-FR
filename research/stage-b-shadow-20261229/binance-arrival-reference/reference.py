"""Local-only arrival-order reference arithmetic. No network, no actual fill authority."""
import os,sys,json,math,stat,hashlib,importlib.util
from pathlib import Path
from fractions import Fraction as F
from decimal import Decimal
R=Path(__file__).resolve().parent
K=Path('/home/northstarlab/df-fr-ket-monthly-declared-profile-20261229-private/prepared-r5/actual-run/venv/lib/python3.12/site-packages/df_fr_runtime/faber_kernel.py')
KPIN='8a08aee2f557e99db9123348bc79145bcfab5c2c6002e38c5757c64ebdab1697'
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def private(p):
 assert p.is_file() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o600
 return p.read_bytes()
def exclusive(name,obj):
 p=R/name
 with p.open('x') as f:json.dump(obj,f,sort_keys=True,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
 assert stat.S_IMODE(p.stat().st_mode)==0o600
def arithmetic(accounts,ret):
 assert K.is_file() and not K.is_symlink() and h(K)==KPIN
 s=importlib.util.spec_from_file_location('pinned_faber',K);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
 out=[];checks=0
 for account,riskstr in accounts:
  risk=F(riskstr);assert 0<=risk<=F(1,4)
  w=[risk,1-risk];prev=[F(0),F(1)];rr=[ret,F(0)]
  for fee in (F(0),F(25,10000)):
   actual,turn,drift=m.step(list(map(float,w)),list(map(float,prev)),list(map(float,rr)),float(fee))
   egross=sum(a*b for a,b in zip(w,rr));et=sum(abs(a-b) for a,b in zip(w,prev))
   exact=(1-fee*et)*(1+egross)-1;ed=[a*(1+b)/(1+egross) for a,b in zip(w,rr)]
   for a,b in [(actual,exact),(turn,et),*zip(drift,ed)]:
    assert math.isfinite(a) and math.isclose(a,float(b),rel_tol=1e-12,abs_tol=1e-12);checks+=1
   assert exact>-1 and min(ed)>=0 and sum(ed)==1 and et<=F(1,2);checks+=1
   out.append({'account':account,'target':list(map(str,w)),'reference_return':str(ret),'hypothetical_fee':str(fee),'net_reference_return':str(exact),'gross_turnover':str(et),'next_weights':list(map(str,ed))})
 return out,checks
def observe(rows,targets,decision,p):
 assert len(rows)==3 and [r['record_index'] for r in rows]==[1,2,3]
 fields={'record_index','received_wall_ns','received_mono_ns','connected_wall_ns','connected_mono_ns','event_ms','open_ms','close_inclusive_ms','end_exclusive_ms','payload','wire_text','raw_cross_clock_strict_diagnostic_pass'}
 assert all(set(r)==fields for r in rows)
 assert all(type(r[x]) is int for r in rows for x in ('received_mono_ns','received_wall_ns','connected_mono_ns','connected_wall_ns'))
 assert all(r['connected_mono_ns']==rows[0]['connected_mono_ns'] and r['received_mono_ns']>r['connected_mono_ns'] for r in rows)
 assert all(rows[i]['received_mono_ns']<rows[i+1]['received_mono_ns'] for i in (0,1))
 assert set(targets)=={'schema','scope','first_closed_received_mono_ns','decision_mono_ns','targets','decision_rule','real_orders','virtual_fills'}
 assert targets['schema']=='DF-FR.ARRIVAL.REFERENCE.FIXED_TARGET.DECISION.v1' and targets['scope']=='ARRIVAL_ORDER_REFERENCE_ONLY' and targets['targets']==p['accounts'] and targets['decision_rule']=='PRELOCKED_FIXED_NOT_PRICE_DEPENDENT' and targets['real_orders']==0 and targets['virtual_fills'] is False
 assert targets['first_closed_received_mono_ns']==rows[0]['received_mono_ns']
 assert set(decision)=={'schema','decision_committed_mono_ns','decision_mono_ns','first_closed_received_mono_ns'}
 assert decision['schema']=='DF-FR.ARRIVAL.REFERENCE.FIXED_TARGET.COMMIT.v1' and decision['first_closed_received_mono_ns']==targets['first_closed_received_mono_ns'] and decision['decision_mono_ns']==targets['decision_mono_ns']
 d=decision['decision_committed_mono_ns'];assert type(d) is int and type(targets['decision_mono_ns']) is int and rows[0]['received_mono_ns']<targets['decision_mono_ns']<=d<rows[1]['received_mono_ns']<rows[2]['received_mono_ns']
 labels=[]
 for row in rows:
  o=json.loads(row['wire_text']);assert o==row['payload'];k=o['k'];assert o['e']=='kline' and o['s']==k['s']=='SOLUSDT' and k['i']=='1m' and k['x'] is True
  a,b,e=k['t'],k['T'],o['E'];assert all(type(x) is int for x in (a,b,e)) and a%60000==0 and b-a==59999 and e>=b
  assert (a,b,e,b+1)==(row['open_ms'],row['close_inclusive_ms'],row['event_ms'],row['end_exclusive_ms'])
  v={x:Decimal(k[x]) for x in ('o','h','l','c','v','q')};assert all(y.is_finite() and y>=0 for y in v.values()) and 0<v['l']<=min(v['o'],v['c'])<=max(v['o'],v['c'])<=v['h']
  labels.append((a,b,e,v['c']))
 assert all(labels[i+1][0]==labels[i][0]+60000 and labels[i+1][2]>labels[i][2] for i in (0,1))
 return F(labels[2][3])/F(labels[1][3])-1
def main():
 p=json.loads(private(R/'protocol.json'));lock=json.loads(private(R/'lock.json'))
 assert lock['protocol_sha256']==h(R/'protocol.json') and lock['code_sha256']==h(Path(__file__))
 src=R;assert src.is_dir() and not src.is_symlink() and stat.S_IMODE(src.stat().st_mode)==0o700
 receipt=json.loads(private(src/'capture-technical-receipt.json'))
 assert receipt['status']=='PASS_LOCAL_THREE_ARRIVAL_ORDERED_CLOSED_REFERENCE_ONLY' and receipt['closed_records']==3 and all(receipt[x] is True for x in ('local_private_readback_verified','decision_persisted','decision_order_verified','source_intra_clock_verified','monotonic_arrival_order_verified')) and receipt['real_orders']==0 and receipt['virtual_fills'] is False and receipt['absolute_cross_clock_qualification']=='HOLD'
 rows=[json.loads(x) for x in private(src/'closed.private.jsonl').splitlines()]
 targets=json.loads(private(src/'decision.private.json'));dec=json.loads(private(src/'decision-commit.private.json'))
 ret=observe(rows,targets,dec,p);out,n=arithmetic(p['accounts'],ret)
 private_result={'scope':p['scope'],'records':rows,'targets':targets,'decision':dec,'results':out,'real_orders':0,'virtual_fills':False,'formal_qualification':'NOT_EVALUATED'}
 exclusive('reference-ledger.private.json',private_result);assert json.loads(private(R/'reference-ledger.private.json'))==private_result
 return {'status':'PASS_LOCAL_ARRIVAL_ORDER_REFERENCE_ONLY_ABSOLUTE_CLOCK_HOLD','closed_records':3,'accounts':2,'reference_intervals':1,'arithmetic_checks':n,'private_readback':True,'process_order_verified':True,'source_clock_verified':False,'real_orders':0,'virtual_fills':0,'economic_values_output':0,'raw_values_output':0,'derived_hashes_output':0,'formal_qualification':'NOT_EVALUATED','decision_eligible':False}
if __name__=='__main__':
 os.umask(0o077);sys.dont_write_bytecode=True
 try:out=main()
 except Exception:out={'status':'HOLD_LOCAL_ARRIVAL_REFERENCE','raw_values_output':0,'economic_values_output':0,'derived_hashes_output':0,'real_orders':0,'virtual_fills':0,'decision_eligible':False}
 try:exclusive('reference-technical.json',out)
 except Exception:raise SystemExit(2) from None
 print(json.dumps(out,sort_keys=True));raise SystemExit(0 if out['status'].startswith('PASS') else 1)
