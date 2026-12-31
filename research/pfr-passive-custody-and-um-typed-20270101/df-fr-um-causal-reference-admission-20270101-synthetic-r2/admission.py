"""Pure synthetic-only UM product/PIT admission. No network, source DB,
account, fee/bracket endpoint, trading, deployment or economic calculation.
Reuses exact existing UM/CM full-directory proof; signed ledger stays separate.
"""
from dataclasses import dataclass
from fractions import Fraction as F
from pathlib import Path
import hashlib,importlib.util,json,sys,re
H=Path.home()
U=H/'df-fr-market-scale-um-contract-r1b-20261230-private/um-contract.py'
S=H/'df-fr-market-scale-native-20261230-synthetic/scale.py'
PINS={U:'aa7ce1d8dd8d629f60acf2992b296734a9b6e0d97b547c0990158bc0b2197da5',S:'0c11a43b8b7ab80118bae052a3b12e3a2425eab88c6e4fb88039eadb4f0dba35',
 H/'df-fr-usdm-cross-source-readside-20261229-private/readside.py':'92bc6c196f6acd3560ca2d595944bcfce3637f21b3f186a19cf5a4147836f80a',
 H/'df-fr-usdm-mark-funding-binding-20261229-private/field-binding.py':'9e25bdd3e067ea489bc2343f470353d06c8ae4ec3efd5d238b3d811e7cfcfee8',
 H/'df-fr-pfr23-cross-flow-20261231-private/study_r2.py':'7fb0408795786054ae81d5415b3ccbb4b6ef00107f7d7a08061a39eb2f630d9b'}
SCOPE='SYNTHETIC_UM_CAUSAL_REFERENCE_ADMISSION_ONLY'
MARK_AGE=15_000_000_000
MARK_GAP=9000
MARK_SCHEDULE_INTERVAL_MS=3000 # selected default @markPrice documented 3s update
BOUNDARY_GUARD_MS=15000
ROLE={'KLINE':'UM_KLINE_CLOSED','MARK':'UM_MARK_INDEX_INDICATIVE','HISTORY':'UM_SETTLED_FUNDING_HISTORY'}
def need(x,c):
    if not x:raise ValueError(c)
def integer(x):return type(x)is int and x>=0
def q(x):
    need(type(x)is str and 0<len(x)<=48,'NUMERIC_TEXT')
    try:v=F(x)
    except (ValueError,ZeroDivisionError):raise ValueError('NUMERIC_TEXT')
    need(abs(v)<=10**14,'NUMERIC_BOUND');return v
def dig(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def pin(p):
    need(p.resolve()==p and p.is_file() and not p.is_symlink() and hashlib.sha256(p.read_bytes()).hexdigest()==PINS[p],'CODE_PIN')
def load(p,name):
    pin(p);spec=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
def existing():
    for p in PINS:pin(p)
    return load(U,'pinned_um_contract_pit'),load(S,'pinned_scale_pit')
def product_from_pair(U,S,pair,symbol,*,cut_mono,cut_wall,boot,clock):
    """Exact UM/CM source pair validated by existing R1b contract. Only
    synthetic receipt scope. Raw metadata is private and never exported."""
    U.require_same_pair(S,pair)
    need(type(symbol)is str and re.fullmatch('[A-Z0-9]{1,30}USDT',symbol),'SYMBOL')
    need(pair.valid(symbol,cut_mono,cut_wall,boot,clock),'AMBIGUOUS_OR_STALE_DIRECTORY')
    raw=U.full_raw(pair.um_raw);rows=[x for x in raw['symbols'] if x['symbol']==symbol];need(len(rows)==1,'UNIQUE_CONTRACT')
    row=rows[0];base=row.get('baseAsset')
    need(symbol==str(base)+'USDT' and base not in ('BTC','ETH','SOL') and row.get('pair')==symbol and row.get('contractType')=='PERPETUAL' and row.get('quoteAsset')==row.get('marginAsset')=='USDT' and row.get('status')=='TRADING' and row.get('underlyingType')=='COIN','UNSUPPORTED_PRODUCT')
    need(integer(row.get('onboardDate')) and row['onboardDate']>0 and integer(row.get('deliveryDate')),'LISTING_OR_DELIVERY_FIELD')
    fs=row.get('filters');need(type(fs)is list and all(type(x)is dict and type(x.get('filterType'))is str for x in fs),'FILTERS')
    by={x['filterType']:x for x in fs};need(len(by)==len(fs),'FILTER_DUPLICATE')
    def band(k,fields):
        need(k in by,'MISSING_'+k);v=tuple(q(by[k].get(x)) for x in fields)
        need(0<v[0]<=v[1] and 0<v[2]<=v[1],'FILTER_RANGE');return tuple(map(str,v))
    prices=band('PRICE_FILTER',('minPrice','maxPrice','tickSize'))
    lot=band('LOT_SIZE',('minQty','maxQty','stepSize'))
    market=band('MARKET_LOT_SIZE',('minQty','maxQty','stepSize'))
    n=by.get('MIN_NOTIONAL');need(type(n)is dict and 'notional' in n and q(n['notional'])>0,'MISSING_TYPED_MIN_NOTIONAL')
    # Use exact tick/step, never pricePrecision/quantityPrecision; current
    # exchangeInfo maintenance/requiredMarginPercent are explicitly ignored.
    d={'scope':SCOPE,'venue':'BINANCE','product':'USDM_PERPETUAL','symbol':symbol,'base':base,'quote':'USDT','settle':'USDT','quantity_unit':'SIGNED_BASE','multiplier':'1','contract_type':'PERPETUAL','listing_event_ms':row['onboardDate'],'declared_delivery_field_ms':row['deliveryDate'],'price_filter':prices,'lot_filter':lot,'market_lot_filter':market,'min_notional':str(q(n['notional'])),'directory_boot':boot,'directory_clock':clock,'directory_validated_cut_mono':cut_mono,'directory_source_pair_digest':dig({'um':pair.um.raw_sha256,'cm':pair.cm.raw_sha256}),'actual_trading_eligibility':'UNKNOWN'}
    return {**d,'contract_id':dig(d)}
def contract_ok(c):
    need(c['scope']==SCOPE and c['product']=='USDM_PERPETUAL' and c['quote']==c['settle']=='USDT' and c['quantity_unit']=='SIGNED_BASE' and c['multiplier']=='1' and c['actual_trading_eligibility']=='UNKNOWN','CONTRACT_SCOPE')
    need(c['contract_id']==dig({k:v for k,v in c.items() if k!='contract_id'}),'CONTRACT_ID')
@dataclass(frozen=True)
class Fact:
    scope:str;role:str;contract_id:str;source_role:str;boot:str;clock:str;invocation:str;segment:str
    event_ms:int;received_ns:int;witness_ns:int;continuous:bool;wire:dict;wire_digest:str
def fact(c,role,*,boot,clock,invocation,segment,event_ms,received_ns,witness_ns,wire,continuous=True):
    """Synthetic fixture helper only; actual witness supplied by existing
    durable writer and independent source receipt, not this helper."""
    contract_ok(c)
    return Fact(SCOPE,role,c['contract_id'],ROLE[role],boot,clock,invocation,segment,event_ms,received_ns,witness_ns,continuous,wire,dig(wire))
def header(f,c,role,active,cut):
    need(type(f)is Fact and f.scope==SCOPE and f.role==role and f.source_role==ROLE[role] and f.contract_id==c['contract_id'],'FACT_IDENTITY')
    need(type(active)is dict and set(active)=={'boot','clock','invocation','segment'} and (f.boot,f.clock,f.invocation,f.segment)==tuple(active[x] for x in ('boot','clock','invocation','segment')),'SOURCE_EPOCH')
    need(f.boot==c['directory_boot'] and f.clock==c['directory_clock'] and f.continuous is True,'SOURCE_GAP_OR_CLOCK')
    need(all(integer(x) for x in (f.event_ms,f.received_ns,f.witness_ns,cut)) and 0<f.received_ns<f.witness_ns<cut,'PIT_WITNESS')
    need(f.event_ms>=c['listing_event_ms'],'BEFORE_PRODUCT_LISTING')
    need(type(f.wire)is dict and f.wire_digest==dig(f.wire),'WIRE_IDENTITY')
def mark(f,c,active,cut):
    header(f,c,'MARK',active,cut);d=f.wire
    req={'e','E','s','p','i','r','T','st'}
    need(req<=set(d)<=req|{'P','ap'} and d['e']=='markPriceUpdate' and d['s']==c['symbol'] and type(d['st'])is int and d['st']==1,'MARK_PRODUCT_FIELDS')
    need(integer(d['E']) and d['E']==f.event_ms and integer(d['T']) and d['T']>d['E'],'PENDING_SCHEDULE_UNKNOWN')
    mp,ip,rate=q(d['p']),q(d['i']),q(d['r']);need(mp>0 and ip>0 and abs(rate)<1,'MARK_DOMAIN')
    for x in ('P','ap'):
        if x in d:need(q(d[x])>=0,'OPTIONAL_PRICE')
    return {'kind':'INDICATIVE_ONLY_NOT_FUNDING_SETTLEMENT','mark':str(mp),'index':str(ip),'indicative_rate':str(rate),'next_boundary_ms':d['T'],'event_ms':d['E'],'known_at_ns':f.witness_ns,'fact_digest':f.wire_digest}
def history(f,c,active,cut):
    header(f,c,'HISTORY',active,cut);d=f.wire
    # Actual Regular/Special must be explicitly typed by trusted history
    # adapter, never guessed. Missing rateType HOLD in this scope.
    need(set(d)=={'symbol','fundingTime','fundingRate','markPrice','rateType'} and d['symbol']==c['symbol'] and d['rateType']=='Regular','FINAL_REGULAR_HISTORY_REQUIRED')
    need(integer(d['fundingTime']) and d['fundingTime']==f.event_ms,'FUNDING_BOUNDARY')
    mp,rate=q(d['markPrice']),q(d['fundingRate']);need(mp>0 and abs(rate)<1,'FUNDING_DOMAIN')
    return {'kind':'FINAL_REGULAR_HISTORY_REFERENCE_ONLY','boundary_ms':d['fundingTime'],'associated_mark':str(mp),'final_rate':str(rate),'known_at_ns':f.witness_ns,'fact_digest':f.wire_digest}
def kline(f,c,active,cut):
    header(f,c,'KLINE',active,cut);d=f.wire;k=d.get('k')
    need(d.get('e')=='kline' and d.get('E')==f.event_ms and d.get('s')==c['symbol'] and type(k)is dict and k.get('s')==c['symbol'] and k.get('i')=='1m' and k.get('x') is True,'KLINE_ID')
    need(integer(k.get('t')) and k['t']%60000==0 and k.get('T')==k['t']+59999 and f.event_ms>=k['T'] and k['t']>=c['listing_event_ms'],'KLINE_LABEL')
    o,h,l,cl=map(q,(k['o'],k['h'],k['l'],k['c']));need(0<l<=min(o,cl)<=max(o,cl)<=h,'KLINE_OHLC')
    return {'open_ms':k['t'],'close':str(cl),'known_at_ns':f.witness_ns}
def prior_mark(c,k,marks,active,cut):
    """Existing readside arrival association rule: latest mark strictly
    witnessed before Kline receive, bounded 15s age. No cross-clock compare."""
    kinfo=kline(k,c,active['KLINE'],cut)
    need(active['KLINE']['invocation']!=active['MARK']['invocation'],'DISTINCT_SOURCE_INVOCATIONS')
    eligible=[]
    for f in marks:
        need(type(f)is Fact and integer(f.witness_ns),'MARK_AVAILABILITY_UNKNOWN')
        if f.witness_ns>=k.received_ns:continue # never read not-yet-known payload
        x=mark(f,c,active['MARK'],k.received_ns)
        need(f.event_ms<=k.event_ms,'MARK_AFTER_KLINE_EVENT_LABEL')
        eligible.append((f,x))
    need(bool(eligible),'NO_PRIOR_MARK')
    eligible.sort(key=lambda t:t[0].witness_ns);seen={}
    for f,x in eligible:
        if f.event_ms in seen:need(f==seen[f.event_ms],'MARK_CONFLICTING_DUPLICATE')
        else:seen[f.event_ms]=f
    ordered=sorted(seen.values(),key=lambda f:f.witness_ns)
    need(all(a.witness_ns<b.received_ns and 0<b.event_ms-a.event_ms<=MARK_GAP for a,b in zip(ordered,ordered[1:])),'MARK_CONTINUITY')
    last=ordered[-1];need(0<k.received_ns-last.witness_ns<=MARK_AGE,'MARK_STALE')
    return {'scope':SCOPE,'contract_id':c['contract_id'],'kline':kinfo,'mark':mark(last,c,active['MARK'],k.received_ns),'absolute_cross_clock':'HOLD_NOT_MAPPED','execution_price':'UNKNOWN_NO_BBO_OR_FILL'}
def funding_boundary(c,pending,realized,position,coverage,active,cut):
    """No absent-history=zero, no indicative-rate charge, no actual funding
    eligibility from local clock. Model position must be explicitly bound
    throughout both sides of ±15s assessment ambiguity in venue event labels."""
    a=mark(pending,c,active['MARK'],cut);b=history(realized,c,active['HISTORY'],cut)
    t=b['boundary_ms'];need(a['next_boundary_ms']==t and a['event_ms']<t and pending.witness_ns<realized.received_ns,'BOUNDARY_SCHEDULE_OR_HISTORY_ORDER')
    need(active['MARK']['invocation']!=active['HISTORY']['invocation'],'DISTINCT_FUNDING_SOURCES')
    need(type(position)is dict and set(position)=={'scope','contract_id','position_id','quantity','quantity_unit','venue_from_ms','venue_through_ms','known_at_ns','timing_rule','position_authority','continuous'} and position['scope']==SCOPE and position['contract_id']==c['contract_id'] and position['timing_rule']=='SYNTHETIC_CONTINUOUS_POSITION_EVENT_LABELS' and position['position_authority']=='SYNTHETIC_DURABLE_OUTSTANDING_MODEL_POSITION_NOT_ORDER_ADMISSION' and position['quantity_unit']=='SIGNED_BASE' and position['continuous'] is True,'POSITION_TIMING_UNQUALIFIED')
    need(position['position_id']==dig({k:v for k,v in position.items() if k!='position_id'}),'POSITION_RECORD_BINDING')
    need(coverage=={'scope':SCOPE,'contract_id':c['contract_id'],'boot':pending.boot,'mark_segment':pending.segment,'history_segment':realized.segment,'boundary_ms':t,'complete_boundaries':[t],'continuous':True,'position_id':position['position_id']},'BOUNDARY_COVERAGE_UNKNOWN')
    need(all(integer(position[k]) for k in ('venue_from_ms','venue_through_ms','known_at_ns')) and position['venue_from_ms']<t-BOUNDARY_GUARD_MS and position['venue_through_ms']>t+BOUNDARY_GUARD_MS and position['known_at_ns']<realized.received_ns,'FUNDING_ELIGIBILITY_AMBIGUITY')
    quantity=q(position['quantity']) # outstanding signed base fact; NOT a new lot/notional admissibility check
    return {'scope':SCOPE,'contract_id':c['contract_id'],'kind':'REGULAR_BOUNDARY_REFERENCE_INPUT_ONLY','boundary_ms':t,'signed_quantity':str(quantity),'final_rate':b['final_rate'],'associated_mark':b['associated_mark'],'known_at_ns':b['known_at_ns'],'funding_eligibility':'SYNTHETIC_MODEL_ONLY_ACTUAL_UNKNOWN','actual_funding_payment':'UNKNOWN_NO_ACCOUNT_EVENT'}
def hypothetical_assumptions(c,policy,max_notional):
    """Explicit hypothetical parameters for model only, not actual account
    fee/bracket or actual leverage permission; no economic calculator."""
    contract_ok(c);need(type(policy)is dict and set(policy)=={'scope','contract_id','basis','fee_rate','initial_margin_ratio','max_leverage','maintenance_tiers'} and policy['scope']==SCOPE and policy['contract_id']==c['contract_id'] and policy['basis']=='HYPOTHETICAL_PREDECLARED_NOT_MEASURED','FEE_OR_MARGIN_UNKNOWN')
    fee,im,lev=map(q,(policy['fee_rate'],policy['initial_margin_ratio'],policy['max_leverage']))
    need(0<=fee<1 and 0<im<=1 and lev>=1 and im*lev>=1,'MODEL_FEE_MARGIN_DOMAIN')
    tiers=policy['maintenance_tiers'];need(type(tiers)is list and 0<len(tiers)<=32,'MISSING_MAINTENANCE_TIER')
    prev=None
    for x in tiers:
        need(type(x)is dict and set(x)=={'floor','cap','rate','cum'},'TIER_FIELDS')
        fl,cp,r,cum=map(q,(x['floor'],x['cap'],x['rate'],x['cum']))
        need(0<=fl<cp and 0<r<1 and cum>=0 and fl*r-cum>=0,'TIER_DOMAIN')
        if prev is None:need(fl==cum==0,'TIER_START')
        else:
            need(fl==prev[1] and r>=prev[2] and fl*r-cum==fl*prev[2]-prev[3],'TIER_GAP_OR_DISCONTINUITY')
        prev=(fl,cp,r,cum)
    need(0<q(max_notional)<=prev[1],'TIER_COVERAGE_UNKNOWN')
    return {'scope':SCOPE,'contract_id':c['contract_id'],'model_fee_rate':str(fee),'model_initial_margin_ratio':str(im),'model_max_leverage':str(lev),'maintenance_tiers':tiers,'actual_fee':'UNKNOWN_ACCOUNT_SPECIFIC','actual_maintenance_bracket':'UNKNOWN_ACCOUNT_SPECIFIC','actual_leverage_permission':'UNKNOWN','actual_liquidation':'UNKNOWN_NO_BBO_CONTINUOUS_MARK_OR_ACCOUNT_RULE'}
def decision_admission(U,S,pair,symbol,*,cut_mono,cut_wall,boot,clock,k,marks,active,policy,max_notional):
    c=product_from_pair(U,S,pair,symbol,cut_mono=cut_mono,cut_wall=cut_wall,boot=boot,clock=clock)
    book=prior_mark(c,k,marks,active,cut_mono)
    model=hypothetical_assumptions(c,policy,max_notional)
    d={'schema':'UM_CAUSAL_REFERENCE_DECISION_V1','scope':SCOPE,'contract':c,'book_input':book,'model_assumptions':model,'decision_cut_ns':cut_mono,'decision_event_label_ms':k.event_ms,'status':'SYNTHETIC_TYPED_INPUT_ONLY','actual_admission':'HOLD_REAL_FEE_BRACKET_ELIGIBILITY_COVERAGE_AND_ADAPTER_NOT_ESTABLISHED','formal_qualification':'NOT_EVALUATED'}
    return {**d,'decision_id':dig(d)}
def verify_decision(decision,replay):
    # Caller must present complete exact original witnessed source/context
    # from independently authenticated atomic observer custody. Never trust
    # a self-hashed decision or substitute a later source snapshot.
    need(type(replay)is dict and set(replay)=={'U','S','pair','symbol','cut_mono','cut_wall','boot','clock','k','marks','active','policy','max_notional'},'MISSING_DECISION_CUSTODY_CONTEXT')
    need(decision==decision_admission(**replay),'DECISION_SEMANTIC_REPLAY')
def settle_regular(decision,replay,*,pending,realized,position,coverage,active,cut):
    verify_decision(decision,replay);c=decision['contract'];dc=decision['decision_cut_ns']
    need(integer(cut) and cut>dc and pending.witness_ns<dc<realized.witness_ns<cut,'FUTURE_SETTLEMENT_CLOCK')
    need(mark(pending,c,active['MARK'],dc)==decision['book_input']['mark'],'ORIGINAL_SCHEDULE_BIND')
    need(realized.event_ms>decision['decision_event_label_ms'],'BOUNDARY_AFTER_DECISION')
    f=funding_boundary(c,pending,realized,position,coverage,active,cut)
    return {'schema':'UM_CAUSAL_REFERENCE_SETTLEMENT_V1','scope':SCOPE,'decision_id':decision['decision_id'],'funding_input':f,'actual_admission':'HOLD_REAL_FEE_BRACKET_ELIGIBILITY_COVERAGE_AND_ADAPTER_NOT_ESTABLISHED','formal_qualification':'NOT_EVALUATED'}
def settle_no_boundary(decision,replay,*,end_k,marks,coverage,active,cut):
    verify_decision(decision,replay);c=decision['contract'];dc=decision['decision_cut_ns'];start=decision['book_input']['mark'];t=start['next_boundary_ms']
    need(integer(cut) and dc<end_k.received_ns<end_k.witness_ns<cut and end_k.event_ms>decision['decision_event_label_ms'],'FUTURE_WINDOW_CLOCK')
    end=prior_mark(c,end_k,marks,active,cut)
    need(t>end_k.event_ms+BOUNDARY_GUARD_MS,'BOUNDARY_MAY_INTERSECT')
    # Local arrival age is not venue-event-label schedule coverage.
    # Require the documented default mark interval through both endpoints,
    # in addition to the existing local ≤15s association rule.
    need(0<=decision['decision_event_label_ms']-start['event_ms']<=MARK_SCHEDULE_INTERVAL_MS and 0<=end_k.event_ms-end['mark']['event_ms']<=MARK_SCHEDULE_INTERVAL_MS,'MARK_ENDPOINT_EVENT_LABEL_GAP')
    need(coverage=={'scope':SCOPE,'contract_id':c['contract_id'],'boot':end_k.boot,'mark_segment':active['MARK']['segment'],'start_event_ms':start['event_ms'],'end_event_ms':end['mark']['event_ms'],'complete_boundaries':[],'continuous':True},'NO_BOUNDARY_COVERAGE_UNKNOWN')
    seen=[]
    for f in marks:
        need(type(f)is Fact and integer(f.witness_ns),'MARK_AVAILABILITY_UNKNOWN')
        if f.witness_ns>=end_k.received_ns:continue
        if not start['event_ms']<=f.event_ms<=end['mark']['event_ms']:continue
        x=mark(f,c,active['MARK'],end_k.received_ns);need(x['next_boundary_ms']==t,'FUNDING_SCHEDULE_CHANGED')
        if not any(f==z for z in seen):seen.append(f)
    seen.sort(key=lambda f:f.witness_ns)
    need(bool(seen) and mark(seen[0],c,active['MARK'],dc)==start and mark(seen[-1],c,active['MARK'],end_k.received_ns)==end['mark'],'NO_BOUNDARY_ENDPOINTS')
    need(all(a.witness_ns<b.received_ns and 0<b.event_ms-a.event_ms<=MARK_SCHEDULE_INTERVAL_MS for a,b in zip(seen,seen[1:])),'MARK_WINDOW_GAP')
    return {'schema':'UM_CAUSAL_REFERENCE_SETTLEMENT_V1','scope':SCOPE,'decision_id':decision['decision_id'],'funding_input':{'kind':'NO_BOUNDARY_IN_WITNESSED_SYNTHETIC_WINDOW','contract_id':c['contract_id'],'actual_funding_payment':'UNKNOWN_NO_ACCOUNT_EVENT'},'actual_admission':'HOLD_REAL_FEE_BRACKET_ELIGIBILITY_COVERAGE_AND_ADAPTER_NOT_ESTABLISHED','formal_qualification':'NOT_EVALUATED'}

def hypothetical_order_delta(c,*,old_quantity,new_quantity,reference_price,order_type):
    """Separate synthetic proposed-order filter diagnostic, never apply current
    lot/minNotional to an already outstanding funding position. Actual market
    fill price and venue-account order eligibility remain UNKNOWN."""
    contract_ok(c);need(order_type in ('LIMIT_MODEL_ONLY','MARKET_MODEL_ONLY'),'ORDER_TYPE')
    old,new,price=map(q,(old_quantity,new_quantity,reference_price))
    need(price>0,'ORDER_REFERENCE_PRICE')
    delta=abs(new-old)
    if delta==0:return {'scope':SCOPE,'status':'NO_MODEL_ORDER_DELTA','actual_order_eligibility':'UNKNOWN'}
    lo,hi,step=map(q,c['lot_filter'] if order_type=='LIMIT_MODEL_ONLY' else c['market_lot_filter'])
    need(lo<=delta<=hi and (delta/step).denominator==1,'ORDER_DELTA_FILTER_HOLD')
    if order_type=='LIMIT_MODEL_ONLY':
        low,high,tick=map(q,c['price_filter']);need(low<=price<=high and (price/tick).denominator==1,'LIMIT_PRICE_FILTER_HOLD')
    need(delta*price>=q(c['min_notional']),'MODEL_MIN_NOTIONAL_HOLD')
    return {'scope':SCOPE,'status':'HYPOTHETICAL_FILTER_DIAGNOSTIC_ONLY','actual_order_eligibility':'UNKNOWN'}
