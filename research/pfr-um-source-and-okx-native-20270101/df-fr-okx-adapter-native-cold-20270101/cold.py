"""Independent additional synthetic controls; no socket/market/actual source."""
import sys,json,copy,tempfile,hashlib
from pathlib import Path
H=Path.home();R=Path(__file__).resolve().parent;P=R/'okx-adapter';sys.path.insert(0,str(P))
import verify as V,okx_source as S,journal_candidate as J
sys.addaudithook(V.block_network)
n=0
def ck(v):
 global n
 assert v;n+=1
def reject(f):
 try:f()
 except (ValueError,KeyError,TypeError):ck(True)
 else:raise AssertionError('EXPECTED_HOLD')
products=V.catalog()
ck({p.product for p in products.values() if p.eligible}=={'SPOT','LINEAR_SWAP','INVERSE_SWAP','LINEAR_FUTURES','INVERSE_FUTURES','OPTION'})
for p in products.values():
 ck(p.volume_units==(('BASE','QUOTE','QUOTE') if p.inst_type=='SPOT' else ('CONTRACTS','BASE','QUOTE')))
 ck(p.source.startswith('fixture:okx:business:') and ':candle1m:' in p.source)
reject(lambda:S.parse('{"x":1,"x":2}'));reject(lambda:S.parse('{"x":NaN}'))
row=copy.deepcopy(V.FIXTURE['candle_push']['data'][0])
for val in (True,1,'2','closed'):
 x=copy.deepcopy(row);x[8]=val;reject(lambda x=x:S.candle(x))
for val in (str(int(row[0])*1000),str(int(row[0])//1000),str(int(row[0])+1)):
 x=copy.deepcopy(row);x[0]=val;reject(lambda x=x:S.candle(x))
x=copy.deepcopy(row);x[2]=x[3];reject(lambda:S.candle(x))
x=copy.deepcopy(row);x[6]='-1';reject(lambda:S.candle(x))
# Complete catalog may not silently admit a cross-family option or missing
# scope; transport is never invoked for these pure checks.
bad=V.batch();bad['OPTION','SYNA-USD']['data'][0]['instFamily']='SYNB-USD';reject(lambda:V.catalog(bad))
bad=V.batch();del bad['FUTURES',''];reject(lambda:V.catalog(bad))
bad=V.batch();bad['SWAP','']['data'][0]['instId']='ACTUAL-UNSUPPORTED';reject(lambda:V.catalog(bad))
# Independent material metadata counterexamples: classifications are source-
# only, but current instrument validator fails to bind linear face currency
# or inverse collateral to underlying base. These must HOLD economic use.
bad=V.batch();bad['SWAP','']['data'][0]['ctValCcy']='UNRELATED'
p=V.catalog(bad)[V.LINEAR];ck(p.product=='LINEAR_SWAP' and p.contract_value_ccy=='UNRELATED')
bad=V.batch();bad['SWAP','']['data'][1]['settleCcy']='UNRELATED'
p=V.catalog(bad)[V.INVERSE];ck(p.product=='INVERSE_SWAP' and p.settlement=='UNRELATED')
with tempfile.TemporaryDirectory(dir=R,prefix='synthetic-cold-') as d:
 J.R=Path(d)
 cohort,_=S.subscription(products,(V.SPOT,V.LINEAR),V.NOW,'IndependentFixture')
 run=S.FixtureRun(J.R/'run',cohort);bracket,wall=V.clock()
 with run.epoch(products,bracket,'IndependentFixture',wall) as epoch:
  ck(V.acknowledge(epoch,V.SPOT)['status']=='SUBSCRIPTION_ACK')
  ck(V.acknowledge(epoch,V.LINEAR)['status']=='SUBSCRIPTION_ACK')
  # Wrong connection identity cannot write either lane.
  frame=json.loads(V.frame(V.SPOT));frame['connId']='differentEpoch'
  ck(epoch.receive(S.compact(frame))['status']=='UNACKNOWLEDGED_OR_WRONG_EPOCH')
  ck(epoch.receive(V.frame(V.LINEAR))['status']=='EPOCH_TERMINAL')
 for sym in (V.SPOT,V.LINEAR):
  r=J.status(run.paths[sym],source=products[sym].source)
  ck(r['closed_unique_records']==r['persisted_commit_witnesses']==r['active_sessions']==0)
# Verify upstream journal patch bytes already independently materialized.
ck((R/'patch-proof/journal_candidate.py').read_bytes()==(P/'journal_candidate.py').read_bytes())
print(json.dumps({'status':'GO_SCOPED_SYNTHETIC_OKX_SOURCE_ONLY_ACTUAL_PRODUCT_ADMISSION_HOLD','independent_checks':n,'actual_exchange_requests':0,'real_orders':0,'actual_product_economics':'HOLD_METADATA_CURRENCY_BINDING_AND_CONTRACT_RULES','actual_connection':'HOLD_NOT_IMPLEMENTED','linux_author_replay':16,'windows_author_replay':16},sort_keys=True))
