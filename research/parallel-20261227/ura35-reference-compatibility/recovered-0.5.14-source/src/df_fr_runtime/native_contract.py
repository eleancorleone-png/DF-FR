"""Immutable synthetic native observation input snapshot and pure receipt oracle.
No live source/timestamp authority; native-submit captures catalog view by value.
"""
from dataclasses import dataclass
from decimal import Decimal
import re,json
from .contract import canonical,digest,_fields,_id,_integer,ContractError

SCHEMA='df-fr/native-observe-spec/v0.1'
HEX=re.compile('[a-f0-9]{64}\\Z')

def _hex(x):
    if type(x) is not str or HEX.fullmatch(x) is None:raise ContractError('INVALID_EVIDENCE_HASH')
    return x

@dataclass(frozen=True)
class NativeSpec:
    experiment_id:str;run_id:str;branch:str;series:str;decision_us:int;view_bytes:bytes;source_sha256:str;spec_sha256:str
    @property
    def market_id(self):return self.series
    def view(self):return json.loads(self.view_bytes)
    def plan(self):return {'schema':'df-fr/native-observe-plan/v0.1','experiment_id':self.experiment_id,'run_id':self.run_id,
            'branch':self.branch,'spec_sha256':self.spec_sha256,'source_sha256':self.source_sha256,'series':self.series,
            'decision_us':self.decision_us,'row_count':len(self.view()['rows']),'scope':'SYNTHETIC_CATALOG_ONLY',
            'adapter':'native_observer_rc11','qualification':'NOT_EVALUATED','real_orders':0}

def parse_obj(o):
    from .catalog import MAX_US,_dec
    _fields(o,('schema','experiment_id','run_id','branch','scope','adapter','view','view_sha256'),'NATIVE_SPEC_FIELDS')
    if o['scope']!='synthetic_fixture' or o['adapter']!='native_observer_rc11' or o['branch'] not in ('A','B'):
        raise ContractError('NATIVE_SCOPE_DISABLED')
    exp=_id(o['experiment_id'],'INVALID_EXPERIMENT_ID');rid=_id(o['run_id'],'INVALID_RUN_ID')
    view=o['view'];_fields(view,('status','series','decision_us','rows','visible_bar_count','eligible_strategy_count','real_market_requests','real_orders'),'NATIVE_VIEW_FIELDS')
    if view['status']!='RESEARCH_ONLY_SYNTHETIC_OBSERVATION':raise ContractError('NATIVE_VIEW_DISABLED')
    for k in ('eligible_strategy_count','real_market_requests','real_orders'):_integer(view[k],0,0,'NATIVE_VIEW_DISABLED')
    series=_hex(view['series']);decision=_integer(view['decision_us'],0,MAX_US,'INVALID_DECISION_TIME');rows=view['rows']
    row_count=_integer(view['visible_bar_count'],1,512,'NATIVE_ROW_LIMIT')
    if type(rows) is not list or len(rows)!=row_count:raise ContractError('NATIVE_ROW_LIMIT')
    previous_open=-1;previous_arrival=-1;series_spec=None
    for row in rows:
        _fields(row,('bar','bar_sha256','available_observations'),'NATIVE_ROW_FIELDS')
        b=row['bar'];_fields(b,('series','venue','instrument','interval_seconds','open_us','end_exclusive_us','ohlcv'),'NATIVE_BAR_FIELDS')
        seconds=_integer(b['interval_seconds'],60,86400,'INVALID_INTERVAL')
        if seconds%60:raise ContractError('NATIVE_INTERVAL_UNSUPPORTED')
        v=_id(b['venue'],'INVALID_VENUE');i=_id(b['instrument'],'INVALID_INSTRUMENT')
        spec={'venue':v,'instrument':i,'interval_seconds':seconds}
        if not v.startswith('SYNTHETIC.') or not i.startswith('SYNTHETIC.') or b['series']!=series or digest(spec)!=series:raise ContractError('NATIVE_SERIES_MISMATCH')
        if series_spec is None:series_spec=spec
        elif series_spec!=spec:raise ContractError('NATIVE_SERIES_MISMATCH')
        start=_integer(b['open_us'],0,MAX_US,'INVALID_OPEN');end=_integer(b['end_exclusive_us'],0,MAX_US,'INVALID_CLOSE')
        if start<=previous_open or start%(seconds*1000000) or end-start!=seconds*1000000:raise ContractError('NATIVE_BAR_TIME')
        previous_open=start
        vals=b['ohlcv']
        if type(vals) is not list or len(vals)!=5:raise ContractError('INVALID_OHLCV')
        parsed=[_dec(x) for x in vals];op,high,low,cl,volume=[p[0] for p in parsed]
        if vals!=[p[1] for p in parsed] or low<=0 or min(op,cl)<low or max(op,cl)>high or high<low or volume<0:raise ContractError('NATIVE_OHLCV_INVALID')
        for d in [op,high,low,cl]:
            if d*100!=int(d*100):raise ContractError('NATIVE_PRECISION_MISMATCH')
        if volume*1000000!=int(volume*1000000):raise ContractError('NATIVE_PRECISION_MISMATCH')
        if digest(b)!=_hex(row['bar_sha256']):raise ContractError('NATIVE_BAR_HASH_MISMATCH')
        available=row['available_observations']
        if type(available) is not list or not available or len(available)>1024:raise ContractError('NATIVE_OBSERVATION_LIMIT')
        refs=set();arrivals=[]
        for z in available:
            _fields(z,('source_id','ordinal','available_us','evidence_sha256','source_sha256'),'NATIVE_OBSERVATION_FIELDS')
            sid=_id(z['source_id'],'INVALID_SOURCE_ID');ordinal=_integer(z['ordinal'],0,1023,'INVALID_OBSERVATION_ORDINAL')
            if (sid,ordinal) in refs:raise ContractError('DUPLICATE_OBSERVATION_REF')
            refs.add((sid,ordinal));_hex(z['evidence_sha256']);_hex(z['source_sha256'])
            arrivals.append(_integer(z['available_us'],end,decision,'NATIVE_AVAILABILITY_MISMATCH'))
        arrival=min(arrivals)
        if arrival<=previous_arrival:raise ContractError('NATIVE_ARRIVAL_ORDER_UNSUPPORTED')
        previous_arrival=arrival
    if digest(view)!=_hex(o['view_sha256']):raise ContractError('NATIVE_VIEW_HASH_MISMATCH')
    return NativeSpec(exp,rid,o['branch'],series,decision,canonical(view),o['view_sha256'],digest(o))

def freeze(path,experiment_id,run_id,branch,series,decision_us):
    from .catalog import observe
    view=observe(path,series,decision_us)
    o={'schema':SCHEMA,'experiment_id':experiment_id,'run_id':run_id,'branch':branch,'scope':'synthetic_fixture',
       'adapter':'native_observer_rc11','view':view,'view_sha256':digest(view)}
    return canonical(o)

def expected_native_result(spec):
    view=spec.view();callbacks=[]
    for row in view['rows']:
        b=row['bar'];event=b['end_exclusive_us']*1000;arrival=min(z['available_us'] for z in row['available_observations'])*1000
        callbacks.append([f'BTCUSDT.BINANCE-{b["interval_seconds"]//60}-MINUTE-LAST-EXTERNAL',event,arrival,arrival,*b['ohlcv']])
    return {'status':'PASS_SCOPED_SYNTHETIC_NATIVE_OBSERVATION','engine':'2.0.0rc11','scope':'SYNTHETIC_CATALOG_ONLY',
            'series':spec.series,'native_instrument_fixture_proxy':'BTCUSDT.BINANCE','decision_us':spec.decision_us,
            'callback_count':len(callbacks),'callbacks_sha256':digest(callbacks),'callbacks':callbacks,
            'available_source_refs':[r['available_observations'] for r in view['rows']],
            'orders':0,'positions':0,'fills':0,'real_orders':0,'real_market_requests':0,
            'virtual_wallet_quote':'10000','virtual_wallet_base':'0','qualification':'NOT_EVALUATED',
            'trade_execution':False,'bar_execution':False}

def wrap(spec,result):
    return {'status':'COMPLETED_SYNTHETIC_NATIVE_OBSERVATION',**spec.plan(),'result':result,'result_sha256':digest(result)}
