"""Pure Binance Spot Demo receipt contracts; no signer/HTTP/client/credential access."""
import re,json,os,stat
from fractions import Fraction as F
from dataclasses import dataclass
from pathlib import Path
HOST='demo-api.binance.com'
READ_SCOPE='BINANCE_SPOT_DEMO_READ_ONLY'
ORDER_SCOPE='BINANCE_SPOT_DEMO_SYNTHETIC_ORDER_CONTRACT_ONLY'
READ={('GET','/api/v3/time'),('GET','/api/v3/account')}
ORDER={('POST','/api/v3/order'),('GET','/api/v3/order'),('GET','/api/v3/myTrades'),('POST','/api/v3/order/test')}
def need(b,tag):
 if not b:raise ValueError(tag)
def verify_transport(r,method,path,scope=READ_SCOPE):
 need(type(r)is dict and r=={'scheme':'https','host':HOST,'method':method,'path':path,'http_status':200,'redirect_count':0,'tls_verified':True,'scope':scope},'DEMO_TRANSPORT_SCOPE')
 need(type(r['http_status'])is int and type(r['redirect_count'])is int and type(r['tls_verified'])is bool,'TRANSPORT_TYPES')
 need((method,path) in (READ if scope==READ_SCOPE else ORDER if scope==ORDER_SCOPE else set()),'OPERATION_SCOPE')
 # A trusted local transport must construct this only after real verification.
 # A caller-supplied dict alone cannot prove an actual Demo account or route.
def text_amount(s):
 need(type(s)is str and 1<=len(s)<=64 and re.fullmatch(r'(0|[1-9][0-9]*)(\.[0-9]+)?',s) is not None,'AMOUNT_TEXT')
 return F(s)
def asset(s):
 need(type(s)is str and re.fullmatch(r'[A-Z0-9]{1,40}',s) is not None,'ASSET')
 return s
def uint(x):
 need(type(x)is int and 0<=x<=2**63-1,'INTEGER')
 return x
def time_receipt(body,r):
 verify_transport(r,'GET','/api/v3/time')
 need(type(body)is dict and set(body)=={'serverTime'} and uint(body['serverTime'])>0,'TIME_RESPONSE')
 return {'scope':READ_SCOPE,'serverTime':body['serverTime']},{'status':'PASS_DEMO_TIME_RESPONSE_SHAPE_ONLY','time_values_output':0,'real_orders':0}
def account_receipt(body,r,expected_uid=None):
 verify_transport(r,'GET','/api/v3/account')
 need(type(body)is dict and body.get('accountType')=='SPOT','ACCOUNT_TYPE')
 uid=uint(body.get('uid'));need(uid>0 and (expected_uid is None or uid==expected_uid),'ACCOUNT_IDENTITY')
 need(type(body.get('permissions'))is list and 'SPOT' in body['permissions'] and all(type(x)is str for x in body['permissions']),'ACCOUNT_SCOPE')
 need(type(body.get('canTrade'))is bool and type(body.get('canDeposit'))is bool and type(body.get('canWithdraw'))is bool,'ACCOUNT_FLAGS')
 uint(body.get('updateTime'))
 b=body.get('balances');need(type(b)is list and len(b)<=10000,'BALANCES')
 out={}
 for x in b:
  need(type(x)is dict and set(x)=={'asset','free','locked'},'BALANCE_ROW')
  a=asset(x['asset']);need(a not in out,'DUP_ASSET')
  text_amount(x['free']);text_amount(x['locked'])
  out[a]={'free':x['free'],'locked':x['locked']}
 # Account flags represent account response metadata, NOT API-key trading
 # permission or permission to withdraw/deposit. No account action granted.
 p={'schema':'df-fr/demo-spot-account-read/v1','scope':READ_SCOPE,'uid':uid,'account_type':'SPOT','updateTime':body['updateTime'],'account_flags':{k:body[k] for k in ('canTrade','canDeposit','canWithdraw')},'permissions':list(body['permissions']),'balances':out,'credential_trade_permission':'UNKNOWN','authorized_order':'NONE'}
 t={'status':'PASS_DEMO_SPOT_ACCOUNT_RESPONSE_SHAPE_ONLY','account_type_verified':True,'account_identity_present_private':True,'asset_amounts_validated_private':True,'credential_trade_permission':'UNKNOWN','order_authorized_by_this_receipt':False,'market_values_output':0,'asset_names_output':0,'balance_values_output':0,'account_ids_output':0,'time_values_output':0,'credentials_output':0,'real_orders':0}
 return p,t
def private_store(path,obj):
 # Caller provides exact new isolated directory authorized for this read only.
 p=Path(path);need(p.parent.is_dir() and not p.parent.is_symlink() and stat.S_IMODE(p.parent.stat().st_mode)==0o700 and not p.exists() and not p.is_symlink(),'PRIVATE_DESTINATION')
 fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w') as f:json.dump(obj,f,sort_keys=True,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
 d=os.open(p.parent,os.O_DIRECTORY)
 try:os.fsync(d)
 finally:os.close(d)
def order_test(body,r):
 verify_transport(r,'POST','/api/v3/order/test',ORDER_SCOPE)
 need(body=={} and type(body)is dict,'TEST_RESPONSE_SCOPE')
 return {'status':'SYNTHETIC_TEST_VALIDATION_ONLY_NO_MATCHING_ENGINE_EFFECT','fills':0,'economic_effect':False}
def order_query(body,r,intent):
 verify_transport(r,'GET','/api/v3/order',ORDER_SCOPE)
 need(type(body)is dict and body.get('symbol')==intent['symbol'] and body.get('clientOrderId')==intent['clientOrderId'] and body.get('side')==intent['side'],'ORDER_IDENTITY')
 order=uint(body.get('orderId'));need(intent.get('orderId') in (None,order),'ORDER_ID')
 # Query endpoint status, not placement ACK.
 status=body.get('status');need(status in ('NEW','PARTIALLY_FILLED','FILLED','CANCELED','PENDING_CANCEL','REJECTED','EXPIRED','EXPIRED_IN_MATCH','PENDING_NEW'),'ORDER_STATUS')
 executed=text_amount(body.get('executedQty'));total=text_amount(body.get('cummulativeQuoteQty'));orig=text_amount(body.get('origQty'))
 need(orig>0 and orig==text_amount(intent['quantity']) and executed<=orig,'ORDER_QUANTITY')
 if status in ('NEW','PENDING_NEW','REJECTED'):need(executed==0,'ORDER_STATE_QUANTITY')
 elif status=='FILLED':need(executed==orig,'ORDER_STATE_QUANTITY')
 elif status=='PARTIALLY_FILLED':need(0<executed<orig,'ORDER_STATE_QUANTITY')
 else:need(executed<orig,'ORDER_STATE_QUANTITY')
 created=uint(body.get('time'));updated=uint(body.get('updateTime'));need(0<created<=updated,'ORDER_TIME_FIELDS')
 need((executed==0)==(total==0),'ORDER_QUOTE')
 return {'symbol':body['symbol'],'clientOrderId':body['clientOrderId'],'side':body['side'],'orderId':order,'status':status,'executedQty':str(executed),'cummulativeQuoteQty':str(total),'origQty':str(orig),'time':created,'updateTime':updated,'terminal':status in ('FILLED','CANCELED','REJECTED','EXPIRED','EXPIRED_IN_MATCH')}
def order_binding(order):
 keys=('symbol','clientOrderId','side','orderId','status','executedQty','cummulativeQuoteQty','origQty','time','updateTime','terminal')
 need(type(order)is dict and set(order)==set(keys),'ORDER_BINDING')
 return tuple(order[k] for k in keys)
@dataclass(frozen=True)
class ValidatedSyntheticTrades:
 order_identity:tuple
 rows:tuple
 completeness_scope:str
def validate_trade_rows(rows,order):
 order_binding(order);need(type(rows) is list,'TRADES_SHAPE')
 out={};buy=order['side']=='BUY'
 for x in rows:
  need(type(x)is dict and x.get('symbol')==order['symbol'] and uint(x.get('orderId'))==order['orderId'] and type(x.get('isBuyer'))is bool and x['isBuyer']==buy,'TRADE_SCOPE')
  i=uint(x.get('id'));tm=uint(x.get('time'));need(order['time']<=tm<=order['updateTime'],'TRADE_TIME_FIELDS');asset(x.get('commissionAsset'))
  q=text_amount(x.get('qty'));px=text_amount(x.get('price'));quote=text_amount(x.get('quoteQty'));fee=text_amount(x.get('commission'));need(q>0 and px>0 and quote>0 and fee>=0,'TRADE_AMOUNTS')
  z={k:x[k] for k in ('symbol','orderId','id','price','qty','quoteQty','commission','commissionAsset','isBuyer','time')}
  if i in out:need(out[i]==z,'TRADE_ID_CONFLICT')
  else:out[i]=z
 # Never reconstruct quoteQty from price*qty; venue reports both.
 need(sum((text_amount(x['qty']) for x in out.values()),F(0))==F(order['executedQty']) and sum((text_amount(x['quoteQty']) for x in out.values()),F(0))==F(order['cummulativeQuoteQty']),'ORDER_TRADES_TOTAL_MISMATCH')
 return list(out.values())
def trades_receipt(rows,r,order,*,complete_query_proven=False):
 verify_transport(r,'GET','/api/v3/myTrades',ORDER_SCOPE)
 # Boolean completeness is only a synthetic fixture premise. Actual account
 # pagination, cursor bounds and exclusive activity remain unproven/HOLD.
 need(complete_query_proven is True,'TRADES_COMPLETENESS')
 z=validate_trade_rows(rows,order)
 return ValidatedSyntheticTrades(order_binding(order),tuple(json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False) for x in z),'SYNTHETIC_DECLARED_COMPLETE_ONLY')
def bound_rows(trades,order):
 need(type(trades)is ValidatedSyntheticTrades and trades.completeness_scope=='SYNTHETIC_DECLARED_COMPLETE_ONLY' and trades.order_identity==order_binding(order),'TRADE_QUERY_BINDING')
 return validate_trade_rows([json.loads(x) for x in trades.rows],order)
def placement_response(body,r,intent):
 verify_transport(r,'POST','/api/v3/order',ORDER_SCOPE)
 need(type(body)is dict and body.get('symbol')==intent['symbol'] and body.get('clientOrderId')==intent['clientOrderId'],'PLACEMENT_IDENTITY')
 order=uint(body.get('orderId'));need(intent.get('orderId') in (None,order),'ORDER_ID')
 # ACK/FULL are receipts still needing query/myTrades; no balance effects here.
 fills=body.get('fills');need(fills is None or type(fills)is list,'PLACEMENT_FILLS_SHAPE')
 return {'orderId':order,'clientOrderId':intent['clientOrderId'],'placement_fills':fills,'effect':'NONE_PENDING_AUTHORITATIVE_QUERY'}
def compare_full(placement,trades,order):
 trades=bound_rows(trades,order)
 need(placement['orderId']==order['orderId'] and placement['clientOrderId']==order['clientOrderId'],'PLACEMENT_ORDER_BINDING')
 f=placement['placement_fills']
 if f is None:return 'ACK_NO_FILL_CLAIM'
 if f==[]:return 'NO_PLACEMENT_FILL_CLAIM'
 idx={x['id']:x for x in trades}
 seen=set()
 for x in f:
  need(type(x)is dict and uint(x.get('tradeId')) in idx and x['tradeId'] not in seen,'PLACEMENT_TRADE_UNKNOWN')
  seen.add(x['tradeId']);y=idx[x['tradeId']]
  need(all(text_amount(x.get(k))==text_amount(y[k]) for k in ('price','qty','commission')) and x.get('commissionAsset')==y['commissionAsset'],'PLACEMENT_TRADE_CONFLICT')
 return 'PLACEMENT_FILLS_MATCH_QUERY_SUBSET'
def totals(account):
 return {a:text_amount(v['free'])+text_amount(v['locked']) for a,v in account['balances'].items()}
def reconcile(before,after,order,trades,base,quote):
 need(before['scope']==after['scope']==READ_SCOPE and before['uid']==after['uid'] and before['account_type']==after['account_type']=='SPOT','ACCOUNT_SCOPE_OR_ID_CHANGED')
 need(order['terminal'] and order['symbol']==base+quote and base!=quote,'UNRESOLVED_ORDER_OR_SYMBOL')
 trades=bound_rows(trades,order)
 # All relevant assets must be explicitly returned (omitZeroBalances=false).
 b=totals(before);a=totals(after);need(set(b)==set(a) and base in b and quote in b,'ACCOUNT_ASSET_UNIVERSE')
 delta={k:F(0) for k in b}
 for t in trades:
  need(t['commissionAsset'] in b,'FEE_ASSET_NOT_IN_ACCOUNT')
  d=1 if t['isBuyer'] else -1
  delta[base]+=d*text_amount(t['qty']);delta[quote]-=d*text_amount(t['quoteQty']);delta[t['commissionAsset']]-=text_amount(t['commission'])
 need(all(b[k]+delta[k]==a[k] for k in b),'ACCOUNT_DELTA_MISMATCH')
 return {'status':'EXACT_SYNTHETIC_SPOT_ACCOUNT_TOTALS_RECONCILED','asset_effects':delta,'free_locked_assignment':'OBSERVED_NOT_INFERRED','attribution':'SYNTHETIC_ISOLATED_ASSUMPTION_ONLY','actual_exclusive_activity':'HOLD_UNPROVEN','actual_query_completeness':'HOLD_UNPROVEN','actual_time_causality':'HOLD_UNPROVEN','formal_qualification':'NOT_EVALUATED'}
def request_disposition(state):
 # Unknown result must use one read-only reconciliation path, never re-POST.
 need(state in ('NEW_RESERVED_ONCE','STOPPED','UNKNOWN','REJECTED','ACKNOWLEDGED','TERMINAL','CONFLICT'),'REQUEST_STATE')
 return 'FIXED_DEMO_INTENT_ONLY' if state=='NEW_RESERVED_ONCE' else 'READ_RECONCILE_ONLY_NO_POST'
