"""Synthetic-only Demo receipt adapter contract. No network or real credential APIs."""
import sys,json,hashlib,hmac,re
from pathlib import Path
from fractions import Fraction
from urllib.parse import urlsplit
R=Path(__file__).resolve().parent
SRC=R.parent/'df-fr-usdm-linear-c5-fixture-20261229-private'
PIN='7dc0c286717269d087608aff2980124660f60c8a88107f7035311969fdeab2f3'
assert hashlib.sha256((SRC/'df_fr_c/mock_contract.py').read_bytes()).hexdigest()==PIN
sys.path.insert(0,str(SRC))
from df_fr_c import mock_contract as C
APP=C.EFFECT_LEDGER_APP
SCOPE=C.EFFECT_LEDGER_SCOPE
DEMO='SYNTHETIC_DEMO_RECEIPT_ONLY'
DUMMY_HOST='synthetic-demo.invalid'
# Abstract fixture operations only: NOT claims about Binance API routes.
OPS={('GET','/fixture/account'),('GET','/fixture/order'),('GET','/fixture/fills'),('GET','/fixture/positions'),('POST','/fixture/order')}
def need(x,reason):
 if not x:raise ValueError(reason)
def route(method,target,redirect=False):
 u=urlsplit(target)
 need(not redirect and u.scheme=='https' and u.netloc==DUMMY_HOST and u.hostname==DUMMY_HOST and not any((u.username,u.password,u.query,u.fragment)) and (method,u.path) in OPS,'ROUTE_REFUSED')
 return method,u.path
def mock_sign(method,target,body):
 # Synthetic fixture only; explicitly not Binance signing or a real credential.
 op=route(method,target)
 return hmac.new(b'fixed-synthetic-test-not-a-credential',C.canonical([op,body]).encode(),hashlib.sha256).hexdigest()
def dec(s,signed=False):
 need(type(s)is str and 1<=len(s)<=64 and re.fullmatch(r'-?(0|[1-9][0-9]*)(\.[0-9]+)?' if signed else r'(0|[1-9][0-9]*)(\.[0-9]+)?',s) is not None,'EXACT_DECIMAL_TEXT')
 return Fraction(s)
ASSETS={'DEMO_QUOTE','DEMO_FEE_ASSET'}
BASE='DEMO_BASE';ORDER='fixture-order-001';CLIENT='fixture-client-001'
def fill(f):
 keys={'scope','id','order_id','client_id','side','qty','price','commission','commission_asset','realized_quote_pnl'}
 need(type(f)is dict and set(f)==keys and f['scope']==DEMO and f['order_id']==ORDER and f['client_id']==CLIENT and f['side']=='BUY','FILL_IDENTITY')
 need(f['commission_asset'] in ASSETS and dec(f['qty'])>0 and dec(f['price'])>0 and dec(f['commission'])>=0,'FILL_FIELDS')
 dec(f['realized_quote_pnl'],True)
 return f
def rec(f):
 return {'event_id':f['id'],'scope':SCOPE,'status':'SYNTHETIC_DEMO_NORMALIZED_NO_DISPATCH','external_dispatches':0,'real_orders':0,'real_funds':False}
def project(opening,events):
 # For this fixed linear new-position fixture only. Actual venue account semantics
 # and funding/fees/other cash events must be reconciled, never inferred.
 need(set(opening)==ASSETS,'OPENING_ASSET_SCOPE')
 balances={k:dec(v,True) for k,v in opening.items()}
 qty=Fraction(0);notional=Fraction(0);fees={k:Fraction(0) for k in ASSETS}
 for f in events:
  f=fill(f);q=dec(f['qty']);px=dec(f['price']);co=dec(f['commission']);asset=f['commission_asset'];r=dec(f['realized_quote_pnl'],True)
  qty+=q;notional+=q*px;fees[asset]+=co
  balances[asset]-=co;balances['DEMO_QUOTE']+=r
 return {'wallet':balances,'position_qty':qty,'filled_notional':notional,'fees_by_asset':fees}
def account_matches(p,observed):
 need(type(observed)is dict and set(observed)=={'wallet','position_qty'} and set(observed['wallet'])==ASSETS,'SNAPSHOT_SHAPE')
 need(p['wallet']=={k:dec(v,True) for k,v in observed['wallet'].items()} and p['position_qty']==dec(observed['position_qty'],True),'RECONCILIATION_HOLD')
 return True
def admission(state,mode):
 need(mode in ('READ_RECONCILE','FIXED_NEW_ORDER'),'OPERATION')
 if mode=='READ_RECONCILE':return 'READ_ONLY_FIXTURE'
 if state in ('STOP_REQUESTED','UNKNOWN_DISPATCH','RECONCILIATION_HOLD','ALREADY_RESERVED'):return 'REFUSED_NEW_ORDER'
 need(state=='AUTHORIZED_FIXED_FIXTURE','NO_AUTH')
 return 'ONE_FIXTURE_ORDER_INTENT_NO_DISPATCH'
def disposition(prior,expected,f,seq):
 # Reuse exact archived C5 fixture admission. Its scope is deliberately
 # artificial (zero external dispatches); never use for actual Demo effects.
 C.audit_prefix(prior,expected)
 fill(f)
 old=next((x for x in prior if x[1]==f['id']),None)
 return C.event_disposition(old,seq,len(prior),f,rec(f),APP)
