import pathlib,hashlib,subprocess,sys,json,sqlite3,collections
SRC=pathlib.Path('/home/northstarlab/df-fr-c-instrument-preflight-20261231-private');DST=pathlib.Path('/home/northstarlab/df-fr-c-instrument-preflight-cold-20261231-private')
N=0
def ck(v,k):
 global N
 if not v:raise AssertionError(k)
 N+=1
def sha(o):return hashlib.sha256(json.dumps(o,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def fmt(n,k):return f'{n//10**k}.{n%10**k:0{k}d}'
Q={'strategy':'SYNTHETIC_TEST_ALPHA','version':1,'account':'SYNTHETIC_ACCOUNT','source':'SYNTHETIC_TEST_SOURCE','scope':'SIMULATED_QUALIFICATION_ONLY','max_target_ticks':6,'real_execution_authorized':False}
Q2={**Q,'strategy':'SYNTHETIC_TEST_BETA','version':2,'max_target_ticks':4}
def grant(q):return {'schema':'synthetic-esa-test-grant/v1','qualification_sha':sha(q),'status':'SIMULATED_QUALIFICATION_ONLY','strategy':q['strategy'],'version':q['version'],'account':q['account'],'source':q['source'],'max_target_ticks':q['max_target_ticks'],'first_tick':1,'valid_until_tick':9,'actual_qualification':'NOT_RUN','real_execution_authorized':False}
A={'schema':'synthetic-owner-control/v1','mode':'OFFLINE_MOCK_ONLY','controller':'SIMULATED_OWNER_FIXTURE','account':'SYNTHETIC_ACCOUNT','revision':1,'grant_hashes':sorted(sha(grant(x)) for x in (Q,Q2)),'real_execution_authorized':False,'credential_access':False,'external_dispatch_allowed':False,'cancel_existing_risk_only':True}
def revoke(r=1):return {'schema':'synthetic-owner-control-revoke/v1','mode':'OFFLINE_MOCK_ONLY','controller':'SIMULATED_OWNER_FIXTURE','account':'SYNTHETIC_ACCOUNT','activation_sha':sha(A),'expected_revision':r,'real_execution_authorized':False}
def target(n,q,x):
 t={'scope':'SYNTHETIC_TARGET_ONLY','strategy':q['strategy'],'version':q['version'],'account':q['account'],'source':q['source'],'qualification_sha':sha(q),'tick':n,'target_ticks':x}
 return {'schema':'synthetic-strategy-target-boundary/v1','mode':'OFFLINE_MOCK_ONLY','target':t,'grant':grant(q),'control_revision':1,'activation_sha':sha(A)}
def call(c,a,obj=None,code=0,fault='none'):
 cmd=[sys.executable,'-B',str(DST/'lifecycle.py'),str(c),a,'--fault',fault]
 if obj is not None:cmd+=['--json',json.dumps(obj)]
 p=subprocess.run(cmd,cwd=DST,capture_output=True,text=True)
 ck(p.returncode==code and not p.stderr,'process '+a+str(code))
 return json.loads(p.stdout) if p.stdout else None
def raw(i,n,side,qty,execution,status,last=0,cum=0,fee=0,trade=-1,order=7):
 cid='SYN'+i[:32];cancel=execution=='CANCELED'
 return {'subscriptionId':17,'event':{'e':'executionReport','E':202,'s':'SYNBASESYNQUOTE','c':'CXL'+i[:32] if cancel else cid,'S':side,'o':'LIMIT','f':'GTC','q':fmt(qty,3),'p':'250.00','P':'0','F':'0','g':-1,'C':cid if cancel else '', 'x':execution,'X':status,'r':'NONE','i':order,'l':fmt(last,3),'z':fmt(cum,3),'L':'250.00' if last else '0','n':fmt(fee,2),'N':'SYNQUOTE' if execution=='TRADE' else None,'T':201,'t':trade,'I':n,'w':False,'m':False,'M':False,'O':200,'Z':fmt(cum*25,2),'Y':fmt(last*25,2),'Q':'0','V':'NONE'}}
def changed(r,**kw):return {**r,'event':{**r['event'],**kw}}
def query(i,side,qty,status,cum,order=7):
 return {'symbol':'SYNBASESYNQUOTE','clientOrderId':'SYN'+i[:32],'side':side,'orderId':order,'status':status,'executedQty':fmt(cum,3),'cummulativeQuoteQty':fmt(cum*25,2),'origQty':fmt(qty,3),'time':200,'updateTime':202,'type':'LIMIT','timeInForce':'GTC','price':'250.00'}
def account(cash,holding,rcash=0,runits=0):
 return {'uid':777,'accountType':'SPOT','permissions':['SPOT'],'canTrade':False,'canDeposit':False,'canWithdraw':False,'updateTime':202,'balances':[{'asset':'SYNBASE','free':fmt(holding-runits,3),'locked':fmt(runits,3)},{'asset':'SYNQUOTE','free':fmt(cash-rcash,2),'locked':fmt(rcash,2)}]}
def facts(c):
 with sqlite3.connect((c/'mock.sqlite').as_uri()+'?mode=ro',uri=True) as d:
  return [json.loads(x[0]) for x in d.execute('select payload from source_facts order by seq')]
def proof(c,cash,holding,fees,rem,rc,ru,events):
 s=call(c,'recover');ck(tuple(s[k] for k in ('cash','holding','fees','remaining','reserved_cash','reserved_units','ledger_events'))==(cash,holding,fees,rem,rc,ru,events),'state')
 d=sqlite3.connect((c/'mock.sqlite').as_uri()+'?mode=ro',uri=True)
 ck(d.execute('pragma integrity_check').fetchall()==[('ok',)] and not d.execute('pragma foreign_key_check').fetchall(),'integrity');ck(d.execute('pragma application_id').fetchone()==(0x44464359,),'app')
 rows=d.execute('select seq,source_id,payload,payload_sha256,receipt,linked_event from source_facts order by seq').fetchall();head=sha({'scope':'STAGE_C_ARTIFICIAL_INSTRUMENT_PREFLIGHT_ONLY','journal':'EMPTY'})
 for j,row in enumerate(rows,1):
  ck(row[0]==j and hashlib.sha256(row[2].encode()).hexdigest()==row[3],'source')
  head=sha([head,list(row)])
 ck(d.execute('select id,event_count,head from authority_checkpoint').fetchall()==[(1,len(rows),head)],'authority')
 f=facts(c)
 for j,x in enumerate(f):
  if x['kind'] in ('report','report_alias','report_identity_conflict','terminal_conflict'):
   ck(j+1<len(f) and f[j+1]['kind']=='raw_trace' and f[j+1]['data']['normalized']==(x['data']['report'] if x['kind']=='report_identity_conflict' else x['data']),'pair')
 tot=collections.Counter();wallet=collections.Counter()
 for e,a,u,v in d.execute('select event_id,mock_account,unit,delta from postings order by event_id,ordinal'):
  tot[e,u]+=v
  if a=='wallet':wallet[u]+=v
 ck(all(v==0 for v in tot.values()) and wallet['PAPER']==cash and wallet['COUPON']==holding,'literal balance');d.close();return s
def start(name,n=4):
 c=DST/('case-'+name);call(c,'init');call(c,'activate',A);i=call(c,'target',target(1,Q,n))['intent_id'];return c,i,{'intent_id':i}
def effect(c,i):return c/('provider-'+i+'.json')
import copy
def request(c,o,notional=False):
 s=call(c,'inspect');tick=s['decisions']
 row={'symbol':'SYNBASESYNQUOTE','status':'TRADING','baseAsset':'SYNBASE','quoteAsset':'SYNQUOTE','baseAssetPrecision':3,'quoteAssetPrecision':2,'baseCommissionPrecision':3,'quoteCommissionPrecision':2,'orderTypes':['LIMIT'],'isSpotTradingAllowed':True,'isMarginTradingAllowed':False,'permissions':['SPOT'],'defaultSelfTradePreventionMode':'NONE','allowedSelfTradePreventionModes':['NONE'],'filters':[{'filterType':'PRICE_FILTER','minPrice':'0.01','maxPrice':'1000.00','tickSize':'0.01'},{'filterType':'LOT_SIZE','minQty':'0.001','maxQty':'1.000','stepSize':'0.001'},{'filterType':'MIN_NOTIONAL','minNotional':'0.25','applyToMarket':True,'avgPriceMins':0}]}
 if notional:row['filters'][2]={'filterType':'NOTIONAL','minNotional':'0.25','maxNotional':'1.50','applyMinToMarket':False,'applyMaxToMarket':False,'avgPriceMins':0}
 e={'timezone':'UTC','serverTime':500+tick,'rateLimits':[],'exchangeFilters':[],'symbols':[row]}
 a={'uid':777,'accountType':'SPOT','permissions':['SPOT'],'canTrade':True,'canDeposit':False,'canWithdraw':False,'updateTime':500+tick,'balances':[{'asset':'SYNBASE','free':fmt(s['holding'],3),'locked':'0'},{'asset':'SYNQUOTE','free':fmt(s['cash'],2),'locked':'0'}]}
 f={'scope':'SYNTHETIC_FEE_BOUND_ONLY','fee_asset':'SYNQUOTE','quote_precision':2,'max_quote_fee_per_base_step':'0.01','base_step':'0.001','real_fee_verified':False}
 return {'intent_id':o['intent_id'],'window':{'scope':'SYNTHETIC_PREFLIGHT_LOGICAL_ONLY','source':'SYNTHETIC_TEST_SOURCE','known_tick':tick,'valid_until_tick':9},'exchange_info':e,'account':a,'fee_policy':f,'source_hashes':{'exchange_info':sha(e),'account':sha(a),'fee_policy':sha(f)}}
def mutate(q,func):
 r=copy.deepcopy(q);func(r);r['source_hashes']={k:sha(r[k]) for k in ('exchange_info','account','fee_policy')};return r
def row(r):return r['exchange_info']['symbols'][0]
def fil(r,i):return row(r)['filters'][i]
c,i,o=start('cold',6);q=request(c,o,True);n=len(facts(c));h=digest(c/'mock.sqlite');s=call(c,'inspect')
call(c,'prepare',o,code=2);call(c,'send',o,code=2)
bad=[
 lambda r:row(r).update(status='HALT'),lambda r:row(r).update(isSpotTradingAllowed=False),
 lambda r:row(r).update(symbol='OTHER'),lambda r:row(r).update(baseAsset='OTHER'),lambda r:row(r).update(quoteAsset='OTHER'),
 lambda r:row(r).update(baseAssetPrecision=True),lambda r:row(r).update(quoteAssetPrecision=3),
 lambda r:row(r).update(permissions=['MARGIN']),lambda r:row(r).update(isMarginTradingAllowed=True),
 lambda r:row(r).update(orderTypes=['MARKET']),lambda r:row(r).update(allowedSelfTradePreventionModes=['NONE','EXPIRE_TAKER']),
 lambda r:fil(r,0).update(tickSize='0.001'),lambda r:fil(r,0).update(minPrice='251.00'),
 lambda r:fil(r,1).update(stepSize='0.002'),lambda r:fil(r,1).update(maxQty='0.005'),
 lambda r:fil(r,2).update(minNotional='1.51'),lambda r:fil(r,2).update(maxNotional='1.49'),
 lambda r:row(r)['filters'].append(copy.deepcopy(fil(r,0))),lambda r:row(r)['filters'].append({'filterType':'UNKNOWN'}),
 lambda r:r['exchange_info'].update(rateLimits=[{}]),lambda r:r['exchange_info'].update(exchangeFilters=[{}]),
 lambda r:r['window'].update(valid_until_tick=1),lambda r:r['window'].update(known_tick=2),lambda r:r['window'].update(source='OTHER'),lambda r:r['window'].update(known_tick=True),
 lambda r:r['account'].update(uid=778),lambda r:r['account'].update(canTrade=False),lambda r:r['account'].update(canWithdraw=True),
 lambda r:r['account']['balances'][1].update(free='9.99'),lambda r:r['account']['balances'][1].update(free='9.99',locked='0.01'),
 lambda r:r['fee_policy'].update(fee_asset='SYNBASE'),lambda r:r['fee_policy'].update(max_quote_fee_per_base_step='0.02'),
 lambda r:r['fee_policy'].update(real_fee_verified=True),lambda r:r.update(intent_id='0'*64)
]
for f in bad:call(c,'instrument_preflight',mutate(q,f),code=2);ck(len(facts(c))==n and digest(c/'mock.sqlite')==h,'invalid no change')
r=copy.deepcopy(q);r['source_hashes']['account']='0'*64;call(c,'instrument_preflight',r,code=2)
call(c,'instrument_preflight',q,code=72,fault='precommit');ck(call(c,'recover')==s and len(facts(c))==n,'preflight rollback')
call(c,'instrument_preflight',q,code=71,fault='postcommit');s=proof(c,1000,0,0,6,156,0,2)
ck(s['pending_preflight'] and s['local_preflight_count']==1 and len(facts(c))==n+1,'preflight durable')
proof0=call(c,'instrument_preflight',q);ck(proof0['quote_ticks']==150 and proof0['quantity_ticks']==6 and proof0['control_revision']==1 and proof0['actual_fee_verified'] is False,'proof')
call(c,'instrument_preflight',mutate(q,lambda r:fil(r,2).update(minNotional='0.50')),code=2)
# Valid altered window replay cannot update original source row; logical tick only, not authenticated freshness.
r=mutate(q,lambda r:r['window'].update(valid_until_tick=8));h=digest(c/'mock.sqlite')
ck(call(c,'instrument_preflight',r)==proof0 and digest(c/'mock.sqlite')==h,'window projection replay no mutation')
d=call(c,'prepare',o);ck(sha(d)==proof0['descriptor_sha'] and facts(c)[-1]['data']['preflight_sha']==sha(proof0),'prepare proof binding')
call(c,'send',o,code=73,fault='post_effect');at=facts(c)[-1]['data'];ck(at['preflight_sha']==sha(proof0) and at['descriptor_sha']==sha(d),'send proof binding')
call(c,'recover_provider',o);call(c,'ingress',raw(i,2,'BUY',6,'TRADE','FILLED',6,6,3,11,101));proof(c,847,6,3,0,0,0,3)
i=call(c,'target',target(2,Q2,0))['intent_id'];o={'intent_id':i};q=request(c,o)
r=mutate(q,lambda r:r['account']['balances'][0].update(free='0.005',locked='0.001'));call(c,'instrument_preflight',r,code=2)
p=call(c,'instrument_preflight',q)['preflight_proof'];ck(p['quote_ticks']==150 and p['quantity_ticks']==6,'sell proof')
call(c,'prepare',o);call(c,'send',o);call(c,'recover_provider',o)
call(c,'ingress',raw(i,3,'SELL',6,'TRADE','FILLED',6,6,2,12,102));proof(c,995,0,5,0,0,0,4)
for mode in ('pause','revoke'):
 a,i,o=start(mode,2);q=request(a,o);call(a,'instrument_preflight',q)
 call(a,mode,revoke() if mode=='revoke' else None)
 for act in ('prepare','send'):call(a,act,o,code=2)
 call(a,'instrument_preflight',q,code=2);s=proof(a,1000,0,0,2,52,0,2);ck(not s['pending_prepared'] and not s['pending_send_attempted'],'control no effect')
for k in ('lifecycle.py','controls.py','receipts.py','spot_offline.py','provider_port.py','instrument_preflight.py','catalog_source.py','df_fr_c/ledger_mock.py','df_fr_c/mock_contract.py','df_fr_c/__init__.py','df_fr_c/ledger_oracle.py'):ck(digest(SRC/k)==digest(DST/k),'untouched')
rec={'status':'GO_APP59_FIXED_SYNTHETIC_PREFLIGHT_ONLY','checks':N,'invalid_preflight_denials':len(bad)+1,'preflight72_71_rollback_replay':True,'prepare_send_exact_proof_binding':True,'synthetic_min_max_notional_and_quantum':True,'buy_sell_literal_account':True,'pause_revoke_no_new_preflight_or_send':True,'valid_window_projection_replay_no_mutation':True,'real_orders':0,'external_dispatches':0,'actual_provider_authority':'NOT_RUN','real_freshness_authority':'NOT_RUN'}
with (DST/'actual-cold-technical.json').open('x') as f:json.dump(rec,f,sort_keys=True)
print(json.dumps(rec,sort_keys=True))

