"""Essential host-only synthetic checkpoint/cursor/authorization test."""
from pathlib import Path
import copy,hashlib,os,subprocess,sys,time
import host as H
O=H.old_checkpoint();W=H.load(H.E/'window.py',H.W_PIN,'fixture_a_window')
I=H.load(H.E/'intent.py',H.I_PIN,'fixture_a_intent')
U=H.load_reader(Path.home()/'df-fr-um-shared-resident-20270102-source-only-r3')
n=0
def ck(v):
 global n
 assert v;n+=1
def hold(fn):
 try:fn()
 except (ValueError,TypeError,KeyError):ck(True)
 else:raise AssertionError('HOLD')
sym='FIXAUSDT';base='FIXA';src='wss://fstream.binance.com/market/ws/fixausdt@kline_1m'
x={'venue':'BINANCE','product':'USDM_PERPETUAL','symbol':sym,'base_asset':base,'quote_asset':'USDT','settle_asset':'USDT','contract_family':'LINEAR','source_id':'BINANCE.USDM.PUBLIC','asset_key':None}
c={'identity':x,'market_id':I.digest({k:x[k] for k in sorted(x) if k not in ('source_id','asset_key')}),'metadata':{'symbol':sym,'pair':sym,'contractType':'PERPETUAL','baseAsset':base,'quoteAsset':'USDT','marginAsset':'USDT','underlyingType':'COIN','status':'TRADING'},'source':src}
now=time.monotonic_ns();d={'symbol':sym,'source':src,'namespace':'a'*64,'boot':'fixture-boot','lease_end_ns':now+1000*10**9}
pre='b'*64;ms='c'*64;mode=H.MODES[0];t=now-1;u=now+100*10**9
trial=H.trial_identity(d,c,pre,ms,mode,t,u);a=H.auth_expected(d,c,pre,ms,mode,trial,t,u)
H.auth(a,d,c,pre,ms,now);ck(True)
hold(lambda:H.auth({**a,'trial_id':'f'*64},d,c,pre,ms,now))
hold(lambda:H.auth(a,{**d,'namespace':'e'*64},c,pre,ms,now))
hold(lambda:H.auth({**a,'budget':{**a['budget'],'public_requests':1}},d,c,pre,ms,now))
cb,proof=H.callback(I,W,None,d,c,pre,a,{'kind':'A_INTENTS_WITHOUT_GENERIC_OR_MARK_AUTHORITY'});ck(proof is None)
r=H.R/'fixture-private-r2';r.mkdir(mode=0o700);db=r/'consumer.sqlite';O.init_db(db)
prior=pc=None;T=1700000040000
for j in range(2):
 rx=time.monotonic_ns();time.sleep(.001);wit=time.monotonic_ns();time.sleep(.001);cut=time.monotonic_ns()
 e={'session_id':'GEN-5-SEG-7','record_index':22+j,'received_mono_ns':rx,'open_ms':T+60000*j,'event_ms':T+60000*(j+1),'open':'100','close':'101'}
 rr={'event':e,'witness_mono_ns':wit,'cursor':{'namespace':d['namespace'],'generation':5,'segment':7,'last_index':22+j,'last_seq':44+j,'last_open_ms':e['open_ms'],'last_witness_ns':wit,'not_before_ns':cut-1,'pending':True}}
 prior,pc,cur=H.step(O,U,W,db,cb,a,d,rr,prior,pc,cut,lambda:None)
 old=O.previous(db);ck(old[0]==old[1]==22+j and old[-1]==pc['durable_witness_ns']==cur['not_before_ns'] and not cur['pending'])
 ck(O.obj(old[5])==prior and pc['state_digest']==W.digest(prior) and old[-1]>old[-2]>wit)
 receipt=O.obj(old[6]);ck(receipt['net'] is None and receipt['funding_status']=='UNKNOWN_NOT_ZERO' and receipt['pnl'] is None and receipt['real_orders']==0)
# Same host step, actual existing synthetic partial callback at exact 1x.
P=H.load(H.E/'partial.py','8df99761fe1ae26063aca6da1ec6afc1484a7c36cd8e7ffb091fd5b6257f7e07','fixture_a_partial')
from types import SimpleNamespace
route=SimpleNamespace(market_key=('UM',sym),symbol=sym,stream=sym.lower()+'@kline_1m',source=src)
now=time.monotonic_ns();trial2=H.trial_identity(d,c,pre,ms,H.MODES[1],now-1,now+100*10**9);a2=H.auth_expected(d,c,pre,ms,H.MODES[1],trial2,now-1,now+100*10**9)
profile={'scope':P.SR.SCOPE,'instrument':['BINANCE','UM_PERPETUAL',sym,base,'USDT','USDT'],'source_class':'HYPOTHETICAL_PREDECLARED','basis':'VIRTUAL_POLICY_NOT_VENUE_RULE','margin_mode':'ISOLATED_VIRTUAL_REFERENCE_ONLY','position_mode':'ONE_WAY_VIRTUAL_REFERENCE_ONLY','known_at':now-10,'valid_until':now+100000000000,'tier_unit':'USDT','virtual_ratio_cap':'1','fixed_fee_reference':'1/2000','tiers':[{'floor':'0','cap':'10000','max_initial_leverage':'8','initial_margin_ratio':'1/5','mmr':'1/50','cum':'0'}],'leverage_fractions':['1/8'],'exposure_fractions':['1/2','1']}
units={'basis':'VIRTUAL_UNITS_NOT_VENUE_LOT','capital_anchor':'1000','quantity_step':'1/1000','max_abs_qty':'1000','fixed_comparator_ratio':'1/2'}
rule=P.F.observation(hashlib.sha256(b'SYNTHETIC_ONLY').hexdigest(),d['boot'],H.CLOCK,now-3,now-2,100000000000)
cb2=P.bind(route,c,pre,profile,units,rule,P.F.R.digest(rule),d['boot'],H.CLOCK,mode=P.I.HOST,window_id=trial2)
db2=r/'gross-fixture.sqlite';O.init_db(db2);prior=pc=None;nonzero=fee_positive=False
for j in range(3):
 rx=time.monotonic_ns();time.sleep(.001);wit=time.monotonic_ns();time.sleep(.001);cut=time.monotonic_ns()
 e={'session_id':'GEN-5-SEG-7','record_index':22+j,'received_mono_ns':rx,'open_ms':T+60000*j,'event_ms':T+60000*(j+1),'open':'100','close':str(100+j)}
 rr={'event':e,'witness_mono_ns':wit,'cursor':{'namespace':d['namespace'],'generation':5,'segment':7,'last_index':22+j,'last_seq':44+j,'last_open_ms':e['open_ms'],'last_witness_ns':wit,'not_before_ns':cut-1,'pending':True}}
 prior,pc,cur=H.step(O,U,W,db2,cb2,a2,d,rr,prior,pc,cut,lambda:None);old=O.previous(db2)
 z=O.obj(old[6]);ck(z['net'] is None and z['funding_status']=='UNKNOWN_NOT_ZERO' and old[-1]==cur['not_before_ns'])
 nonzero|=any(W.Fraction(v['modeled_signed_qty'])!=0 for v in z['partial_components'].values())
 fee_positive|=any(W.Fraction(v['modeled_fee_component_interval'])>0 for v in z['partial_components'].values())
ck(nonzero and fee_positive)
ck(subprocess.run([sys.executable,'-B',H.__file__,'actual'],capture_output=True).returncode==78)
print('PASS_A_SHARED_NATIVE_CHECKPOINT_SOURCE_ONLY',n,'ACTUAL_NETWORK=0 ACTUAL_ORDERS=0')
