"""FR032 constant-size snapshot conservative arena native case; FR025 inherited at pinned source. No real data/orders."""
import hashlib,json,sys,subprocess,os,time
from pathlib import Path
from decimal import Decimal as D, ROUND_DOWN
from importlib.metadata import version
import ir
ROOT=Path(__file__).resolve().parents[1]
START=1735862400000
LOT=D('.001');FEE=D('.001');Q8=D('100000000')
def need(x,m):
 if not x:raise ValueError(m)
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def signed(s):return 'WARMUP' if s is None else 'LONG' if s else 'FLAT'
def expected(capital,depth,rule,rows,seq,depths):
 # Independent integer arithmetic: quote 1e-8 USDT, base .001 BTC, prices cents.
 need(capital==5000 and rule=='proportional','FIXED_DEPTH_AND_POLICY');cash=capital*100000000;base=0;ledger=[];consumed={};last_depth={}
 for i,(source,s) in enumerate(zip(rows,seq)):
  c=int(source[6]);t=source[2];size=int(D(depths[i])*1000)
  row={'t':t,'signal':signed(s),'cash_before8':cash,'base_before_lot':base,'action':'NONE','requested_lot':0,'filled_lot':0,'price_cents':0,'fee8':0,'remaining_lot':0}
  if s is None:row['reason']='WARMUP'
  elif (s and base) or (not s and not base):row['reason']='HOLD_POSITION' if s else 'FLAT'
  else:
   side='BUY' if s else 'SELL';px=100*c+(5 if s else -5)
   w=((cash+base*c*100000)//(c*1000000) if rule=='proportional' else 350000//c) if s else base
   if w<=0:row['reason']='ZERO_SIZE'
   elif w*px*1000<10*100000000:row['reason']='MIN_NOTIONAL'
   elif s and w*px*1001>cash:row['reason']='CASH_BUDGET'
   elif not s and w>base:row['reason']='INVENTORY'
   else:
    key=('ASK' if s else 'BID',px)
    # R28-E03-C scoped actual observation: matching-attempt-conditioned size reset.
    if key in last_depth and last_depth[key]!=size:consumed.pop(key,None)
    last_depth[key]=size
    prior=consumed.get(key,0);available=size-prior;need(0<=available<=size,'ORACLE_DEPTH');q=min(w,available);consumed[key]=prior+q;fee=q*px;notional=q*px*1000
    cash+=(-notional-fee) if s else (notional-fee);base+=q if s else -q
    row.update(action=side,requested_lot=w,filled_lot=q,price_cents=px,fee8=fee,remaining_lot=w-q,reason='OK',consumed_before_lot=prior,available_lot=available)
  need(cash>=0 and base>=0,'ORACLE_BALANCE');row.update(cash_after8=cash,base_after_lot=base);ledger.append(row)
 return ledger
def verify(actual,oracle,source_rows,seq,capital):
 rows=actual['rows'];orders=actual['orders'];fills=actual['fills'];cancels=actual['cancels'];events=actual['events']
 need(len(rows)==len(oracle)==len(seq)==len(source_rows) and len(rows) in (120,1000,10000,100000) and actual['reveals']==[(r[2],v) for r,v in zip(source_rows,seq)] and not actual['errors'] and actual['open_orders']==0,'NATIVE_COVERAGE')
 bytime={o['t']:o for o in orders};ids={o['id'] for o in orders}
 need(len(bytime)==len(ids)==len(orders) and len(set(cancels))==len(cancels) and set(cancels)<=ids,'ORDER_IDS')
 fmap={}
 for f in fills:
  need(f['id'] in ids,'ORPHAN_FILL');fmap.setdefault(f['id'],[]).append(f)
 expect_events=[];seen=set();submitted=0;positive=0;partial=0;zero=0;fee8=0;spread8=0;unfilled=0
 for r,x in zip(rows,oracle):
  t=x['t'];ns=(t+1)*1000000
  need(r['t']==t and r['signal']==x['signal'] and r['action']==x['action'] and r['reason']==x['reason'] and D(r['requested'])*1000==x['requested_lot'],'RISK_DECISION_'+str(t))
  need(D(r['cash_before'])*Q8==x['cash_before8'] and D(r['base_before'])*1000==x['base_before_lot'],'PRE_BALANCE_'+str(t))
  expect_events += [('BAR',t*1000000),('SNAPSHOT',ns)]
  if x['action']=='NONE':
   need(t not in bytime,'PHANTOM_ORDER');continue
  need(t in bytime,'ABSENT_ORDER');o=bytime[t];oid=o['id'];seen.add(oid);submitted+=1;expect_events.append(('SUBMIT',ns))
  need(D(o['requested'])*1000==x['requested_lot'] and D(o['limit_price'])*100==x['price_cents'] and o['side']==x['action'],'ORDER_REQUEST')
  q=x['filled_lot'];res=x['remaining_lot'];fl=fmap.get(oid,[])
  need(D(o['filled'])*1000==q and D(o['leaves'])*1000==res,'ORDER_QUANTITY_'+str(t))
  if q:
   need(len(fl)==1,'FILL_COUNT_'+str(t));f=fl[0];commission,ccy=f['commission'].split()
   need(f['side']==x['action'] and f['ns']==ns and f['liquidity']=='TAKER' and ccy=='USDT' and D(f['qty'])*1000==q and D(f['price'])*100==x['price_cents'] and D(commission)*Q8==x['fee8'],'FILL_EXACT_'+str(t))
   expect_events.append(('FILL',ns));positive+=1
   if res:partial+=1
  else:
   need(not fl and x['fee8']==0 and x['cash_before8']==x['cash_after8'] and x['base_before_lot']==x['base_after_lot'],'ZERO_FILL_ACCOUNT');zero+=1
  if res:
   need(o['status']=='CANCELED' and oid in cancels,'IOC_CANCEL_'+str(t));expect_events.append(('CANCEL',ns))
  else:need(q>0 and o['status']=='FILLED' and oid not in cancels,'FILLED_TERMINAL')
  fee8+=x['fee8'];spread8+=q*5*1000;unfilled+=res
 need(seen==ids and submitted==len(orders) and positive==len(fills) and len(cancels)==partial+zero and events==expect_events,'ALL_EVENTS')
 need(D(actual['cash'])*Q8==oracle[-1]['cash_after8'] and D(actual['base'])*1000==oracle[-1]['base_after_lot'],'FINAL_BALANCE')
 end8=oracle[-1]['cash_after8']+oracle[-1]['base_after_lot']*int(source_rows[-1][6])*100000
 return {'submitted_orders':submitted,'fill_count':positive,'partial_count':partial,'zero_fill_cancels':zero,'all_cancels':len(cancels),'fee_quote':str(D(fee8)/Q8),'spread_cost_quote':str(D(spread8)/Q8),'fee_plus_spread_fraction_initial':str(D(fee8+spread8)/Q8/D(capital)),'unfilled_base':str(D(unfilled)/1000),'end_equity_at_synthetic_mark':str(D(end8)/Q8)}
def run_case(case,source_rows,depths,chunk=None):
 capital,depth,rule=5000,2,'proportional';seq=case['signals'];CS=[int(r[6]) for r in source_rows]
 need(len(CS)==len(seq)==len(depths)==120 and all(type(x) is str and x in ('0.100','0.300') for x in depths),'CASE_SIZE')
 need(version('nautilus-trader')=='2.0.0rc11','ENGINE_PIN')
 from nautilus_trader.backtest import BacktestEngine
 from nautilus_trader.config import BacktestEngineConfig,StrategyConfig,LoggerConfig
 from nautilus_trader.common import LogLevel
 from nautilus_trader.execution import MakerTakerFeeModel,DefaultFillModel
 from nautilus_trader.model import AccountType,BookType,Currency,Money,OmsType,Venue,Bar,BarType,OrderBookDepth,BookOrder,Price,Quantity,OrderSide,TimeInForce,RecordFlag
 from nautilus_trader.trading import Strategy
 from nautilus_trader.testkit.providers import TestInstrumentProvider
 ins=TestInstrumentProvider.btcusdt_binance();iid=ins.id;venue=Venue('BINANCE');btc=Currency.from_str('BTC');usdt=Currency.from_str('USDT')
 need(ins.min_notional.as_decimal()==D(10) and ins.size_increment.as_decimal()==D('.000001') and ins.price_increment.as_decimal()==D('.01'),'FIXTURE_RULE')
 bt=BarType.from_str(str(iid)+'-1-MINUTE-LAST-EXTERNAL');e=BacktestEngine(config=BacktestEngineConfig(logging=LoggerConfig(stdout_level=LogLevel.ERROR)))
 class Seat(Strategy):
  def __init__(self):
   super().__init__(StrategyConfig());self.prefix=[];self.rows=[];self.orders=[];self.fills=[];self.cancels=[];self.errors=[];self.seen=set();self.events=[];self.current_signal=None;self.reveals=[]
  def balance(self):
   a=self.cache.account_for_venue(venue);q=a.balance_total(usdt).as_decimal();b=a.balance_total(btc).as_decimal()
   need(a.balance_free(usdt).as_decimal()==q and a.balance_free(btc).as_decimal()==b and self.cache.orders_open_count()==0,'NOT_FREE_OR_OPEN')
   return q,b
  def on_start(self):self.subscribe_bars(bt);self.subscribe_book_depth(iid,BookType.L2_MBP)
  def on_bar(self,b):
   t=b.ts_event;need(str(b.bar_type)==str(bt) and b.ts_init==t==self.clock.timestamp_ns(),'BAR_EVENT')
   ms=t//1000000;need(t%1000000==0 and ms==START+(len(self.prefix)+1)*60000,'BAR_TIME')
   if self.prefix:need(self.prefix[-1][2] in self.seen,'MISSING_BOOK')
   row=[ms-60000,ms-1,ms,*[str(x.as_decimal()) for x in (b.open,b.high,b.low,b.close,b.volume)],'0',0,'0','0'];idx=len(self.prefix);src=source_rows[idx];need(row[:3]==src[:3] and [D(v) for v in row[3:8]]==[D(v) for v in src[3:8]],'ACTUAL_BAR_BINDING');self.prefix.append(row);self.current_signal=None;self.events.append(('BAR',t))
  def on_book_depth(self,b):
   ns=b.ts_event;need(b.instrument_id==iid and b.ts_init==ns==self.clock.timestamp_ns(),'BOOK_EVENT');need(self.prefix and ns%1000000==0,'NO_BAR')
   t=self.prefix[-1][2];need(ns==(t+1)*1000000 and t not in self.seen,'QUOTE_TIME_DUP');need(len(b.bids)==len(b.asks)==1,'BOOK_LEVELS')
   bid,ask=b.bids[0],b.asks[0];mark=D(self.prefix[-1][6]);dep=bid.size.as_decimal()
   need(bid.price.as_decimal()==mark-D('.05') and ask.price.as_decimal()==mark+D('.05') and dep==ask.size.as_decimal()==D(depths[len(self.prefix)-1]),'BOOK_VALUES')
   cash,base=self.balance();need(base%LOT==0 and cash>=0 and base>=0,'BALANCE')
   self.seen.add(t);self.events.append(('SNAPSHOT',ns))
   idx=len(self.prefix)-1
   if idx<5:computed=None
   else:
    feature={'value':str(D(self.prefix[-1][6])-D(self.prefix[-2][6])),'unit':'synthetic_quote_delta','closed_ms':t,'observed_ms':t,'published_ms':t,'recorded_ms':t}
    d=ir.evaluate(case['compiled'],t+1,{'delta1':feature})
    need(d['status'] in ('LONG_RESEARCH_INTENT','CASH_RESEARCH_INTENT') and d['active_virtual_eligible'] is False,'IR_INTENT')
    computed=d['status']=='LONG_RESEARCH_INTENT'
   need(computed is seq[idx],'ONLINE_PREFIX_PARITY')
   self.current_signal=computed;self.reveals.append((t,computed));s=computed;need(type(s) is bool or s is None,'SIGNAL')
   row={'t':t,'signal':signed(s),'cash_before':str(cash),'base_before':str(base),'action':'NONE','requested':'0','reason':'UNSET'};self.rows.append(row)
   if s is None:row['reason']='WARMUP';return
   if (s and base>0) or (not s and base==0):row['reason']='HOLD_POSITION' if s else 'FLAT';return
   want=((cash+base*mark)*D('.1')/mark if rule=='proportional' else D(350)/mark) if s else base
   want=(want/LOT).to_integral_value(rounding=ROUND_DOWN)*LOT;px=ask.price if s else bid.price;v=px.as_decimal();cost=want*v*FEE
   if want<=0:row['reason']='ZERO_SIZE';return
   if want*v<D(10):row['reason']='MIN_NOTIONAL';return
   if s and want*v+cost>cash:row['reason']='CASH_BUDGET';return
   if not s and want>base:row['reason']='INVENTORY';return
   need(want<=D(9000),'MAX_QTY');side='BUY' if s else 'SELL';row.update(action=side,requested=str(want),reason='OK')
   o=self.order_factory.limit(iid,OrderSide.BUY if s else OrderSide.SELL,Quantity.from_str(format(want,'.6f')),px,time_in_force=TimeInForce.IOC,post_only=False)
   self.orders.append((o.client_order_id,t));self.events.append(('SUBMIT',ns));self.submit_order(o)
  def on_order_filled(self,f):
   self.events.append(('FILL',f.ts_event));self.fills.append({'id':str(f.client_order_id),'side':str(f.order_side),'qty':str(f.last_qty.as_decimal()),'price':str(f.last_px.as_decimal()),'commission':str(f.commission),'ns':f.ts_event,'liquidity':str(f.liquidity_side)})
  def on_order_canceled(self,f):self.events.append(('CANCEL',f.ts_event));self.cancels.append(str(f.client_order_id))
  def on_order_denied(self,f):self.errors.append(str(f.reason))
  def on_order_rejected(self,f):self.errors.append(str(f.reason))
 try:
  e.add_venue(venue=venue,oms_type=OmsType.NETTING,account_type=AccountType.CASH,book_type=BookType.L2_MBP,starting_balances=[Money(capital,usdt),Money(0,btc)],fee_model=MakerTakerFeeModel(maker_rate=D(0),taker_rate=D('.001')),fill_model=DefaultFillModel(prob_fill_on_limit=1.,prob_slippage=0.,random_seed=123),trade_execution=False,bar_execution=False,liquidity_consumption=True)
  e.add_instrument(ins);data=[]
  def price(x):return Price.from_str(format(D(x),'.2f'))
  for i,source in enumerate(source_rows):
   o,h,l,c,v=map(D,source[3:8]);t=source[2]*1000000;tt=t+1000000
   data.append(Bar(bt,price(o),price(h),price(l),price(c),Quantity.from_str(format(v,'.6f')),t,t))
   data.append(OrderBookDepth(iid,[BookOrder(OrderSide.BUY,price(D(c)-D('.05')),Quantity.from_str(format(D(depths[i]),'.6f')),1)],[BookOrder(OrderSide.SELL,price(D(c)+D('.05')),Quantity.from_str(format(D(depths[i]),'.6f')),2)],[1],[1],RecordFlag.F_SNAPSHOT.value|RecordFlag.F_LAST.value,i+1,tt,tt))
  a=Seat();e.add_strategy(a)
  if chunk is None:
   e.add_data(data);e.run()
  else:
   for off in range(0,len(data),chunk):
    e.add_data(data[off:off+chunk]);e.run(streaming=True);e.clear_data()
   e.end()
  cash,base=a.balance();orders=[]
  for oid,t in a.orders:
   o=e.cache.order(oid);orders.append({'id':str(oid),'t':t,'status':str(o.status),'filled':str(o.filled_qty.as_decimal()),'leaves':str(o.leaves_qty.as_decimal()),'requested':str(o.quantity.as_decimal()),'limit_price':str(o.price.as_decimal()),'side':str(o.side)})
  actual={'rows':a.rows,'orders':orders,'fills':a.fills,'cancels':a.cancels,'errors':a.errors,'events':a.events,'cash':str(cash),'base':str(base),'open_orders':e.cache.orders_open_count(),'reveals':a.reveals}
  oracle=expected(capital,depth,rule,source_rows,seq,depths)
  try:
   metrics=verify(actual,oracle,source_rows,seq,capital)
   if case['case_id']=='ab1f8700ee2668e5cef4f3e6ba91bb763cf2b735eeb6dd36bd5d39e2a9b242c2':
    need(metrics['submitted_orders']==59 and metrics['fill_count']==2 and metrics['all_cancels']==58 and metrics['zero_fill_cancels']==57 and oracle[7]['filled_lot']==0,'FR031_CONTROL')
  except (ValueError,KeyError,TypeError,IndexError,ArithmeticError) as ex:
   return {'status':'HOLD','case_id':case['case_id'],'scene':case['scene'],'candidate':case['candidate'],'signal_sha':case['signal_sha'],'rows_sha':case['rows_sha'],'actual':actual,'oracle':oracle,'error':type(ex).__name__+':'+str(ex)[:200],'actual_market_data':False}
  return {'status':'PASS_SCOPED','case_id':case['case_id'],'scene':case['scene'],'candidate':case['candidate'],'signal_sha':case['signal_sha'],'rows_sha':case['rows_sha'],'capital':capital,'depth':depths,'rule':rule,'rows':actual,'oracle':oracle,'metrics':metrics,'case_hash':case['case_id']}
 finally:e.dispose()
def load_manifest(expected_hash):
 here=Path(__file__).resolve().parent;p=here/'manifest.json';need(not p.is_symlink() and p.stat().st_size<=2000000,'MANIFEST_FILE');raw=p.read_bytes();need(sha(raw)==expected_hash,'MANIFEST_PIN');m=json.loads(raw)
 need(m['schema']=='DF-FR030-SYNTHETIC-V1' and m['synthetic_only'] is True and m['prefix_checks']==14880 and m['valid_points']==14260 and m['warmup']==620,'SCOPE')
 refraw=(ROOT/'df-fr-016/actual.json').read_bytes();need(sha(refraw)=='dd6a6f5a2383cd1f9dd9ee45b6ee252d3d8b694d6603cbb0b782d70acd171f43','REFERENCE');ref=json.loads(refraw);refs={(r['scene'],r['id']):r['signal_sha'] for r in ref['pairs']};sc={r['scene']:r['rows_sha'] for r in ref['scene_reports']}
 need(set(m['scenes'])==set(sc) and len(m['cases'])==124,'SCENES_CASES');seen=set();ids=set();dyn={r['id'] for r in ref['pairs'] if r['dynamic']};allids={r['id'] for r in ref['pairs']};subset={min(dyn),min(allids-dyn)}
 for name,v in m['scenes'].items():
  r=v['rows'];need(len(r)==120 and sha(canon(r))==v['rows_sha']==sc[name],'ROW_PIN');need(all(x[:3]==[START+i*60000,START+(i+1)*60000-1,START+(i+1)*60000] for i,x in enumerate(r)),'ROW_TIME')
 for x in m['cases']:
  key=(x['scene'],x['candidate']);need(key not in seen and key in refs and x['case_id'] not in ids,'CASE_DUP');seen.add(key);ids.add(x['case_id']);s=x['signals'];need(len(s)==120 and s[:5]==[None]*5 and all(type(v)is bool for v in s[5:]),'SIGNALS');need(sha(canon(s))==x['signal_sha']==refs[key] and x['rows_sha']==sc[x['scene']] and sha(canon(x['ast']))==x['ast_sha'],'CASE_BINDING');need(x['paired']==(x['candidate'] in subset),'PAIR_SELECTION');need(x['case_id']==sha(canon({k:x[k] for k in ('scene','candidate','ast_sha','rows_sha','signal_sha')})),'CASE_ID')
 need(seen==set(refs) and sum(x['paired'] for x in m['cases'])==8,'CASE_COVERAGE');return m

def main():
 os.umask(0o077);need(len(sys.argv)==4 and sys.argv[1]=='--case','MODE');i=int(sys.argv[2]);need(0<=i<124,'INDEX');m=load_manifest(sys.argv[3]);c=m['cases'][i];print(json.dumps(run_case(c,m['scenes'][c['scene']]['rows']),sort_keys=True))
if __name__=='__main__':
 try:main()
 except Exception as ex:print(json.dumps({'status':'HOLD','error':type(ex).__name__+':'+str(ex)[:220]}));sys.exit(2)
