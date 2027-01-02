"""Pure candidate, no network, credential, journal or ledger access.
Actual host must independently derive a fresh nonfrozen mark-boundary plan,
reserve its product/boundary once and separately admit the actual source."""
from pathlib import Path
import hashlib,importlib.util,sys
from decimal import Decimal
from urllib.parse import urlencode
P=Path.home()/'df-fr-um-mark-funding-source-20270101-synthetic-r2/source.py'
PIN='563e2ff2131461207618c24a10343580cb8916b6b3677d1651591a190487995d'
def need(v,r):
    if not v:raise ValueError(r)
need(P.resolve()==P and P.is_file() and not P.is_symlink() and hashlib.sha256(P.read_bytes()).hexdigest()==PIN,'BASE_SOURCE_PIN')
spec=importlib.util.spec_from_file_location('pinned_funding_window_base',P)
F=importlib.util.module_from_spec(spec);sys.modules[spec.name]=F;spec.loader.exec_module(F)
SCOPE='UM_WINDOWED_FINAL_REGULAR_FUNDING_SOURCE_CANDIDATE'
SECOND=10**9;PAD_MS=60_000;DELAY=600*SECOND;EXPIRY=900*SECOND;MAX_RX=25*SECOND
HOLD='HOLD_EXTERNAL_NEW_SCOPE_AND_RESERVATION'
def plan(base,*,prior_scope,prior_symbol):
    F.check_history_plan(base)
    need(type(prior_scope)is str and prior_scope and type(prior_symbol)is str and prior_symbol and base['source_scope_id']!=prior_scope and base['symbol']!=prior_symbol,'NEW_SCOPE_AND_PRODUCT_REQUIRED')
    t=base['boundary_ms'];post=base['earliest_local_request_ns'];need(t>PAD_MS,'BOUNDARY')
    url=F.HISTORY_GET+'?'+urlencode({'symbol':base['symbol'],'startTime':t-PAD_MS,'endTime':t+PAD_MS,'limit':2})
    z={'scope':SCOPE,'base_plan_id':base['plan_id'],'prior_scope_id':prior_scope,'prior_symbol':prior_symbol,
       'source_scope_id':base['source_scope_id'],'contract_id':base['contract_id'],'symbol':base['symbol'],'boot':base['boot'],'clock':base['clock'],
       'boundary_ms':t,'earliest_request_ns':post+DELAY,'expires_ns':post+EXPIRY,'method':'GET','url':url,
       'request_reservation_key':F.digest({'source_scope_id':base['source_scope_id'],'contract_id':base['contract_id'],'symbol':base['symbol'],'boundary_ms':t}),
       'requests_reserved':1,'retries':0,'actual_admission':HOLD}
    return {**z,'plan_id':F.digest(z)}
def validate(base,z):
    need(type(z)is dict and 'prior_scope_id' in z and 'prior_symbol' in z,'WINDOW_FIELDS')
    need(F.digest(z)==F.digest(plan(base,prior_scope=z['prior_scope_id'],prior_symbol=z['prior_symbol'])),'WINDOW_PLAN_MISMATCH')
def parse(base,z,receipt,raw,strict):
    validate(base,z)
    need(type(receipt)is dict and set(receipt)=={'scope','plan_id','boot','clock','requested_url','final_url','status','complete','request_start_ns','receive_ns','witness_ns','raw_sha256'},'RECEIPT_FIELDS')
    need(receipt['scope']==SCOPE and receipt['plan_id']==z['plan_id'] and receipt['boot']==z['boot'] and receipt['clock']==z['clock'] and receipt['requested_url']==receipt['final_url']==z['url'] and type(receipt['status'])is int and receipt['status']==200 and receipt['complete'] is True,'RECEIPT_BIND')
    a,b,c=(receipt[k] for k in ('request_start_ns','receive_ns','witness_ns'))
    need(all(type(v)is int for v in (a,b,c)) and z['earliest_request_ns']<=a<=b<c<z['expires_ns'] and b-a<=MAX_RX,'REQUEST_WINDOW')
    need(type(raw)is bytes and 0<len(raw)<=F.MAX_HISTORY_BYTES and F.raw_digest(raw)==receipt['raw_sha256'],'RAW_PIN')
    # Limit=2 intentionally: extra rows (including Special), empty,
    # nearby timestamp or missing final mark remain unresolved. No
    # nearest-label inference, zero default, pagination or retry.
    d=strict(raw);need(type(d)is list and len(d)==1,'MISSING_OR_AMBIGUOUS_FINAL_HISTORY')
    x=d[0];need(type(x)is dict and set(x)=={'symbol','fundingTime','fundingRate','markPrice','rateType'} and x['symbol']==z['symbol'] and type(x['fundingTime'])is int and x['fundingTime']==z['boundary_ms'] and x['rateType']=='Regular','HISTORY_PRODUCT_OR_RULE')
    need(type(x['fundingRate'])is str and type(x['markPrice'])is str,'HISTORY_NUMBER')
    try:r,m=Decimal(x['fundingRate']),Decimal(x['markPrice'])
    except Exception:raise ValueError('HISTORY_NUMBER')
    need(r.is_finite() and abs(r)<1 and m.is_finite() and 0<m<=10**12,'HISTORY_NUMBER')
    return {'scope':SCOPE,'kind':'PARSED_FINAL_REGULAR_HISTORY_REFERENCE_ONLY','base_plan_id':z['base_plan_id'],'window_plan_id':z['plan_id'],'contract_id':z['contract_id'],'source_scope_id':z['source_scope_id'],'wire':x,'event_ms':x['fundingTime'],'received_ns':b,'witness_ns':c,'raw_sha256':receipt['raw_sha256'],'position_at_boundary':'UNKNOWN','actual_funding_payment':'UNKNOWN','net':None,'actual_admission':HOLD}
if __name__=='__main__':raise SystemExit(78)
