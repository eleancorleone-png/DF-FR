import os,sys,json,math,stat,hashlib,importlib.util,time
from pathlib import Path
from fractions import Fraction as F
from decimal import Decimal
R=Path(__file__).resolve().parent
K=Path('/home/northstarlab/df-fr-ket-monthly-declared-profile-20261229-private/prepared-r5/actual-run/venv/lib/python3.12/site-packages/df_fr_runtime/faber_kernel.py')
KPIN='8a08aee2f557e99db9123348bc79145bcfab5c2c6002e38c5757c64ebdab1697'
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(name,obj):
 p=R/name
 with p.open('x') as f:
  json.dump(obj,f,sort_keys=True,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
 assert stat.S_IMODE(p.stat().st_mode)==0o600
def main():
 p=json.loads((R/'protocol.json').read_bytes());lock=json.loads((R/'lock.json').read_bytes())
 assert h(R/'protocol.json')==lock['protocol_sha256'] and h(Path(__file__))==lock['code_sha256']
 src=Path(sys.argv[1]);assert src.is_file() and not src.is_symlink() and stat.S_IMODE(src.stat().st_mode)==0o600
 o=json.loads(src.read_bytes())
 assert set(o)=={'scope','venue','symbol','interval_seconds','capture_mode','records'}
 assert o['scope']=='LOCAL_PROSPECTIVE_CLOSED_SOURCE' and o['venue']=='BINANCE' and o['symbol']==p['symbol'] and o['interval_seconds']==60 and o['capture_mode']=='SEPARATELY_RECEIVED_CLOSED_EVENTS'
 z=o['records'];assert type(z) is list and len(z)==2
 for r in z:
  assert set(r)=={'open_ms','end_exclusive_ms','received_ms','closed','close'}
  a,b,t=r['open_ms'],r['end_exclusive_ms'],r['received_ms']
  assert all(type(x) is int for x in (a,b,t)) and a%60000==0 and b-a==60000 and r['closed'] is True
  assert lock['locked_ms']<a and b<=t<=b+p['max_receive_delay_ms'] and t<=time.time_ns()//1000000
  assert type(r['close']) is str and Decimal(r['close']).is_finite() and Decimal(r['close'])>0
 assert z[0]['end_exclusive_ms']==z[1]['open_ms'] and z[0]['received_ms']<z[1]['end_exclusive_ms'] and z[0]['received_ms']<z[1]['received_ms']
 assert K.is_file() and not K.is_symlink() and h(K)==KPIN
 s=importlib.util.spec_from_file_location('pinned_kernel',K);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
 ret=F(Decimal(z[1]['close']))/F(Decimal(z[0]['close']))-1
 results=[];checks=0
 for acct,weight in p['accounts']:
  risk=F(weight);assert 0<=risk<=F(1,4)
  w=[risk,1-risk];prev=[F(0),F(1)];rr=[ret,F(0)]
  for fee in (F(0),F(25,10000)):
   r,t,d=m.step(list(map(float,w)),list(map(float,prev)),list(map(float,rr)),float(fee))
   gross=sum(i*j for i,j in zip(w,rr));turn=sum(abs(i-j) for i,j in zip(w,prev))
   er=(1-fee*turn)*(1+gross)-1;dd=[i*(1+j)/(1+gross) for i,j in zip(w,rr)]
   for act,ex in [(r,er),(t,turn),*zip(d,dd)]:
    assert math.isfinite(act) and math.isclose(act,float(ex),abs_tol=1e-12,rel_tol=1e-12);checks+=1
   assert er>-1 and min(dd)>=0 and sum(dd)==1 and turn<=F(1,2);checks+=1
   results.append({'account':acct,'hypothetical_fee':str(fee),'target':list(map(str,w)),'reference_change':str(ret),'net_reference_return':str(er),'gross_turnover':str(turn),'next_weights':list(map(str,dd))})
 private={'scope':p['scope'],'source':o,'results':results,'real_orders':0,'virtual_fills':False,'qualified':False}
 write('private-reference-ledger.json',private);assert json.loads((R/'private-reference-ledger.json').read_bytes())==private
 return {'status':'PASS_LOCAL_PROSPECTIVE_REFERENCE_WEIGHT_ONLY','accounts':2,'closed_events':2,'reference_intervals':1,'arithmetic_checks':checks,'private_readback':True,'real_orders':0,'virtual_fills':0,'economic_values_output':0,'derived_hashes_output':0,'formal_qualification':'NOT_EVALUATED'}
if __name__=='__main__':
 os.umask(0o077);sys.dont_write_bytecode=True
 try:out=main()
 except Exception:out={'status':'HOLD_LOCAL_PROSPECTIVE_REFERENCE_CONTRACT','real_orders':0,'virtual_fills':0,'economic_values_output':0,'derived_hashes_output':0}
 try:write('technical.json',out)
 except Exception:raise SystemExit(2) from None
 print(json.dumps(out,sort_keys=True));raise SystemExit(0 if out['status'].startswith('PASS') else 1)
