"""Scoped synthetic wiring check, not a market/economic experiment."""
import hashlib,importlib.util,sys,copy
from pathlib import Path
from fractions import Fraction as Q
from types import SimpleNamespace
import intent as I
old=Path.home()/'df-fr-um-windowed-cultivation-20270102-source-only-r1/intent.py'
assert hashlib.sha256(old.read_bytes()).hexdigest()=='726e0d05a93ad68c07f36022a84ffb2779ca21fbd60e806d603c30f83ff7d243'
sp=importlib.util.spec_from_file_location('prior_unchanged_intent',old);O=importlib.util.module_from_spec(sp);sys.modules[sp.name]=O;sp.loader.exec_module(O)
n=0
def ck(v):
 global n
 assert v;n+=1
sym='FIXAUSDT';base='FIXA';st='fixausdt@kline_1m';src='wss://fstream.binance.com/market/ws/'+st
route=SimpleNamespace(symbol=sym,market_key=('UM',sym),stream=st,source=src)
x={'venue':'BINANCE','product':'USDM_PERPETUAL','symbol':sym,'base_asset':base,'quote_asset':'USDT','settle_asset':'USDT','contract_family':'LINEAR','source_id':'BINANCE.USDM.PUBLIC','asset_key':None}
cfg={'identity':x,'market_id':I.digest({k:x[k] for k in sorted(x) if k not in ('source_id','asset_key')}),'metadata':{'symbol':sym,'pair':sym,'contractType':'PERPETUAL','baseAsset':base,'quoteAsset':'USDT','marginAsset':'USDT','underlyingType':'COIN','status':'TRADING'},'source':src}
model={'basis':'HYPOTHETICAL_RATIO_SEARCH_SPACE_NOT_MARGIN_PERMISSION','risk_cap':'1','fixed_target_ratio':'1/2','attempts_per_arm_per_cycle':2,'cycle':3,'pool_cap':8}
args=(route,cfg,'0'*64,model);kw={'mode':I.HOST,'window_id':'a'*64}
prior=O.bind(*args,**kw);new=I.bind(*args,**kw);f=I.bind(*args,**kw,supply='MATCHED_FREE');s=I.bind(*args,**kw,supply='R3_ROC_SEEDED')
a=b=c=d=None;aliases=0
T=1700000040000
for j in range(29):
 label=T+60000*j;px=str(100+(j%7)-j//8)
 e={'session_id':'GEN-3-SEG-2','record_index':22+j,'received_mono_ns':100+j,'open_ms':label,'event_ms':label+60000,'open':px,'close':px}
 if j<5:
  z=prior(a,e);y=new(b,e);ck(z==y);a=z['state'];b=y['state']
 z=f(c,e);y=s(d,e);c=z['state'];d=y['state']
 frr=z['receipt'];srr=y['receipt'];periods={23:5,26:10,29:20};ready=j+1>=23;due=(j+1) in periods
 ck(frr['warmup_status']==srr['warmup_status']==('READY' if ready else 'HOLD_INSUFFICIENT_FRESH_CAUSAL_CLOSES'))
 for arm in I.G.ARMS:
  ff=frr['arms'][arm];ss=srr['arms'][arm]
  ck(len(ff['attempts'])==len(ss['attempts'])==(2 if due and arm!='cash' else 0))
  if due and arm!='cash':
   ck(all(v['spec']['n'] in (1,2,3,4) and v['source']=='NATIVE_FREE' for v in ff['attempts']))
   ck([v['spec']['kind'] for v in ss['attempts']]==['trend','reversion'] and all(v['spec']['n']==periods[j+1] and v['reference_indicator']=='roc.'+str(periods[j+1]) for v in ss['attempts']))
   for v in ff['attempts']+ss['attempts']:
    if v['admission_reason']=='CAUSAL_BEHAVIOR_ALIAS':ck(not v['accepted'] and v['behavior_alias_id'] is not None);aliases+=1
  for a0 in (ff,ss):
   ck(a0['economic_feedback'] is None and a0['selection']=='NOT_EVALUATED' and a0['net'] is None)
   ck(all(v['quantity'] is None and abs(Q(v['ratio']))<=1 for v in a0['targets'].values()))
 ck(frr['real_orders']==srr['real_orders']==frr['actual_fills']==srr['actual_fills']==0)
ck(aliases>0)
# A missing bar cannot contribute to a fresh seed warmup.
try:s(d,{**e,'record_index':e['record_index']+1,'open_ms':e['open_ms']+120000,'event_ms':e['event_ms']+120000,'received_mono_ns':e['received_mono_ns']+1})
except ValueError:ck(True)
else:raise AssertionError('GAP')
print('PASS_R3_ROC_SOURCE_ONLY_WIRING',n,'ACTUAL_REQUESTS=0 ECONOMIC_EVALUATIONS=0')
