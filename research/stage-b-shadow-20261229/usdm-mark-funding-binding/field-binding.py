"""Synthetic-only mark/settled funding event binding; no market transport or trade."""
import sys,json,hashlib,copy
from pathlib import Path
sys.dont_write_bytecode=True
BASE=Path('/home/northstarlab/df-fr-usdm-linear-c5-fixture-20261229-private')
PIN='1e3c3a9aaf947ae4d0fb586dff054fba49159d27d657b62af0d05624f2d3c49c'
assert hashlib.sha256((BASE/'usdm_linear_fixture.py').read_bytes()).hexdigest()==PIN
sys.path.insert(0,str(BASE))
from usdm_linear_fixture import funding,risk_mark,q,Q,need,ContractError
from df_fr_c.mock_contract import sha
MARK='SYNTHETIC_USDM_MARK_STREAM'
HISTORY='SYNTHETIC_USDM_FUNDING_HISTORY'
MARK_KIND='PENDING_RATE_SNAPSHOT'
HISTORY_KIND='SETTLED_RATE_HISTORY'
PRODUCT=('BINANCE_USDM_REFERENCE','LINEAR_USDT_PERPETUAL','SYNTHUSDT')
SCOPE='SYNTHETIC_CONTROL'
RULE='ARTIFICIAL_ASSUMPTION_NOT_VENUE_FACT'
def clock(n):
    return type(n) is int and n>=0
def envelope(wire,source,event,received,witness,segment,gap=False):
    need(source in (MARK,HISTORY),'HOLD_SOURCE_KIND')
    need(all(map(clock,(event,received,witness))) and event<=received<witness,'HOLD_UNWITNESSED_PIT')
    need(type(segment) is str and bool(segment) and gap is False,'HOLD_SOURCE_GAP')
    return {'scope':SCOPE,'source':source,'product':PRODUCT,'event':event,'received':received,'witness':witness,'segment':segment,'source_gap':gap,'wire':wire,'wire_sha':sha(wire)}
def validate(ev,asof,source):
    need(type(ev) is dict and set(ev)=={'scope','source','product','event','received','witness','segment','source_gap','wire','wire_sha'},'HOLD_ENVELOPE')
    need(ev['scope']==SCOPE and ev['source']==source and ev['product']==PRODUCT,'HOLD_SOURCE_PRODUCT_IDENTITY')
    need(all(map(clock,(ev['event'],ev['received'],ev['witness'],asof))) and ev['event']<=ev['received']<ev['witness']<=asof,'HOLD_UNWITNESSED_PIT')
    need(type(ev['segment']) is str and bool(ev['segment']) and ev['source_gap'] is False,'HOLD_SOURCE_GAP')
    need(sha(ev['wire'])==ev['wire_sha'],'HOLD_WIRE_IDENTITY')
    return ev['wire']
def mark(ev,asof):
    d=validate(ev,asof,MARK)
    required={'e','E','s','p','i','r','T','st'}
    need(type(d) is dict and required<=set(d)<=required|{'P','ap'},'HOLD_MARK_FIELDS')
    need(d['e']=='markPriceUpdate' and d['s']==PRODUCT[2] and type(d['st']) is int and d['st']==1,'HOLD_MARK_PRODUCT')
    need(clock(d['E']) and d['E']==ev['event'] and clock(d['T']) and d['T']>ev['event'],'HOLD_MARK_CLOCK')
    need(ev['witness']<d['T'],'HOLD_PENDING_SCHEDULE_PIT')
    m,idx,r=q(d['p']),q(d['i']),q(d['r'])
    need(m>0 and idx>0 and abs(r)<1,'HOLD_MARK_DOMAIN')
    return {'kind':MARK_KIND,'market_event':d['E'],'known_at':ev['witness'],'next_boundary':d['T'],'mark':str(m),'index':str(idx),'indicative_rate':str(r),'source_key':ev['wire_sha'],'segment':ev['segment']}
def settled(ev,asof):
    d=validate(ev,asof,HISTORY)
    need(type(d) is dict and set(d)=={'symbol','fundingTime','fundingRate','markPrice','rateType'},'HOLD_HISTORY_FIELDS')
    need(d['symbol']==PRODUCT[2] and d['rateType']=='Regular','HOLD_HISTORY_PRODUCT_OR_RULE')
    need(clock(d['fundingTime']) and d['fundingTime']==ev['event'],'HOLD_HISTORY_CLOCK')
    m,r=q(d['markPrice']),q(d['fundingRate'])
    need(m>0 and abs(r)<1,'HOLD_HISTORY_DOMAIN')
    return {'kind':HISTORY_KIND,'boundary':ev['event'],'known_at':ev['witness'],'associated_mark':str(m),'settled_rate':str(r),'source_key':ev['wire_sha'],'segment':ev['segment']}
def reference(pending,history,position,asof,coverage):
    p=mark(pending,asof);h=settled(history,asof)
    need(p['next_boundary']==h['boundary'],'HOLD_FUNDING_BOUNDARY_MISMATCH')
    # Same synthetic research continuity cohort. Live Kline/mark/history source segment IDs
    # are distinct; never pretend local session IDs match. A separate witnessed coverage
    # proof spanning all relevant clocks is required for any future actual implementation.
    need(type(coverage) is dict and coverage=={'scope':SCOPE,'mark_segment':p['segment'],'history_segment':h['segment'],'boundary':h['boundary'],'continuous':True},'HOLD_CROSS_SOURCE_COVERAGE')
    need(type(position) is dict and position.get('confirmed')=='FIXED_ARTIFICIAL_POSITION_FACT_NO_FILL' and position.get('product')==PRODUCT,'HOLD_POSITION_IDENTITY')
    pos={k:position[k] for k in ('quantity_base','position_event_time','position_available_at')}
    f={'schedule_known_at':p['known_at'],'funding_time':h['boundary'],
       'mark_event_time':h['boundary'],'mark_available_at':h['known_at'],'rate_available_at':h['known_at'],
       'processing_time':asof,'position_event_time':pos['position_event_time'],'position_available_at':pos['position_available_at'],
       'source_gap':False,'funding_rate':h['settled_rate'],'mark_price':h['associated_mark'],
       'index_price':p['index'],'rate_type':'Regular','quantity_base':pos['quantity_base'],'rule_status':RULE}
    # The historical mark is associated by the history endpoint, not inferred from a matching tick.
    # Earlier index is solely a diagnostic observable; it is not historical boundary index.
    value=funding(f,pos)
    risk=risk_mark(Q(900)+value,Q(100),q(pos['quantity_base']),Q(1000),q(h['associated_mark']),Q(1,200))
    return {'scope':'REFERENCE_ONLY_NO_POSTINGS','value':str(value),'associated_mark':h['associated_mark'],'risk':risk,'source_keys':[p['source_key'],h['source_key']],'decision_clock':asof,'prior_index_only':p['index']}
def main():
    # One fixed artificial boundary; stream rate and mark intentionally disagree
    # with history. Only history may determine the deferred economic reference.
    p=envelope({'e':'markPriceUpdate','E':100,'s':'SYNTHUSDT','p':'1050','i':'900','r':'0.002','T':200,'st':1,'P':'0','ap':'1040'},MARK,100,105,106,'M1')
    h=envelope({'symbol':'SYNTHUSDT','fundingTime':200,'fundingRate':'0.001','markPrice':'1100','rateType':'Regular'},HISTORY,200,210,211,'H1')
    pos={'confirmed':'FIXED_ARTIFICIAL_POSITION_FACT_NO_FILL','product':PRODUCT,'quantity_base':'0.1','position_event_time':50,'position_available_at':51}
    cv={'scope':SCOPE,'mark_segment':'M1','history_segment':'H1','boundary':200,'continuous':True}
    checks=0;reject=[]
    def ck(b):
        nonlocal checks
        assert b;checks+=1
    def mutated(ev,**fields):
        z=copy.deepcopy(ev);z['wire'].update(fields);z['wire_sha']=sha(z['wire']);return z
    def ref(p_=p,h_=h,pos_=pos,t=212,c=cv):return reference(p_,h_,pos_,t,c)
    def bad(fn,reason):
        try:fn()
        except ContractError as e:ck(str(e)==reason);reject.append(reason)
        else:raise AssertionError(reason)
    ck(mark(p,106)['kind']==MARK_KIND)
    ck(mark(p,106)['indicative_rate']=='1/500')
    ck(settled(h,211)['kind']==HISTORY_KIND)
    a=ref();ck(a['value']=='-11/100' and a['associated_mark']=='1100')
    ck(Q(a['value'])!= -Q('0.1')*Q('1050')*Q('.002'))
    ck(Q(a['value'])!= -Q('0.1')*Q('900')*Q('.001'))
    ck(a['risk']['unrealized_pnl_mark_quote']=='10')
    ck(ref()==a) # deterministic pure reference; not a payment or persistent effect
    bad(lambda:ref(t=199),'HOLD_UNWITNESSED_PIT')
    bad(lambda:ref(t=210),'HOLD_UNWITNESSED_PIT')
    bad(lambda:ref(h_=p),'HOLD_SOURCE_PRODUCT_IDENTITY')
    bad(lambda:ref(p_=mutated(p,st=2)),'HOLD_MARK_PRODUCT')
    bad(lambda:ref(p_=mutated(p,T=201)),'HOLD_FUNDING_BOUNDARY_MISMATCH')
    bad(lambda:ref(p_=mutated(p,x=1)),'HOLD_MARK_FIELDS')
    bad(lambda:ref(p_=mutated(p,T=105)),'HOLD_PENDING_SCHEDULE_PIT')
    bad(lambda:ref(h_=mutated(h,rateType='Special')),'HOLD_HISTORY_PRODUCT_OR_RULE')
    bad(lambda:ref(h_=mutated(h,markPrice=None)),'FIXED_RATIONAL_TEXT')
    bad(lambda:ref(h_=mutated(h,fundingTime=201)),'HOLD_HISTORY_CLOCK')
    bad(lambda:ref(h_=dict(h,source_gap=True)),'HOLD_SOURCE_GAP')
    bad(lambda:ref(h_=dict(h,wire_sha='bad')),'HOLD_WIRE_IDENTITY')
    bad(lambda:ref(h_=dict(h,product=('WRONG',))),'HOLD_SOURCE_PRODUCT_IDENTITY')
    bad(lambda:ref(c=dict(cv,continuous=False)),'HOLD_CROSS_SOURCE_COVERAGE')
    bad(lambda:ref(c=dict(cv,history_segment='H2')),'HOLD_CROSS_SOURCE_COVERAGE')
    bad(lambda:ref(pos_=dict(pos,confirmed='UNKNOWN')),'HOLD_POSITION_IDENTITY')
    bad(lambda:ref(pos_=dict(pos,position_available_at=201)),'HOLD_POSITION_PIT')
    r={'status':'PASS_SYNTHETIC_DEFERRED_FUNDING_BINDING_REFERENCE_ONLY','checks':checks,'rejected':reject,'reference':a,'kernel_pin':PIN,'same_history_duplicate':'PURE_DETERMINISTIC_NO_EFFECT','live_coverage':'UNKNOWN','live_collector':'NOT_RUN','ledger_postings':0,'market_requests':0,'real_orders':0,'virtual_fills':0,'frozen_reads':0}
    print(json.dumps(r,sort_keys=True,indent=2))
if __name__=='__main__':main()

