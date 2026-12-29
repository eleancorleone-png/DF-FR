"""Pure research-universe material selector. No network, orders, account or registry writes."""
from decimal import Decimal,Context,localcontext,ROUND_HALF_EVEN,InvalidOperation
from collections import defaultdict,deque
from df_fr_runtime.contract import digest
FIELDS=('quote_turnover','market_cap','oi_notional','spread_bp')
PRODUCTS={'SPOT','USDM_PERPETUAL','USDM_DELIVERY','COINM_PERPETUAL','COINM_DELIVERY'}
PRIORITY={'HIGH':0,'MID':1,'LOW':2,'UNKNOWN':3,'N_A':4}
def need(x,msg):
 if not x:raise ValueError(msg)
def dc(x):
 need(type(x) is str and 0<len(x)<=64,'METRIC_DECIMAL')
 with localcontext(Context(prec=64,rounding=ROUND_HALF_EVEN,Emin=-999,Emax=999,flags=[],traps=[InvalidOperation])):
  v=Decimal(x)
  need(v.is_finite() and v>=0 and len(v.as_tuple().digits)<=64 and -64<=v.adjusted()<=64,'METRIC_DOMAIN')
  return v
def identity(x):
 keys={'venue','product','symbol','base_asset','quote_asset','settle_asset','contract_family','source_id','asset_key'}
 need(type(x)is dict and set(x)==keys,'IDENTITY_FIELDS')
 need(all(type(x[k])is str and 0<len(x[k])<=96 for k in keys-{'asset_key'}) and (x['asset_key'] is None or type(x['asset_key']) is str and 0<len(x['asset_key'])<=96),'IDENTITY_VALUE')
 need(x['product'] in PRODUCTS,'UNSUPPORTED_PRODUCT')
 if x['product']=='SPOT':need(x['settle_asset']==x['quote_asset'] and x['contract_family']=='NONE','SPOT_IDENTITY')
 elif x['product'].startswith('USDM'):need(x['settle_asset']==x['quote_asset'] and x['contract_family']=='LINEAR','USDM_IDENTITY')
 else:need(x['settle_asset']==x['base_asset'] and x['contract_family']=='INVERSE','COINM_IDENTITY')
 # Source id is provenance, not a second market identity; duplicate venue/product/symbol refused.
 return digest({k:x[k] for k in sorted(keys-{'source_id','asset_key'})})
def availability(x,clock,cut,max_age):
 return type(x['received_mono_ns']) is int and x['clock_id']==clock and 0<=cut-x['received_mono_ns']<=max_age
def metric(name,raw,identity,cfg):
 if name=='oi_notional' and identity['product']=='SPOT':
  return ('N_A',None) if raw is None else ('INVALID_SPOT_OI',None)
 if raw is None:return 'UNKNOWN',None
 if type(raw)is not dict or set(raw)!={'value','unit','currency','source_id','clock_id','received_mono_ns','semantics_verified','subject_kind','subject_id'}:return 'INVALID_SCHEMA',None
 if raw['semantics_verified'] is not True or raw['source_id'] not in cfg['metric_sources'][name]:return 'UNKNOWN_UNVERIFIED_SOURCE_OR_UNIT',None
 if not availability(raw,cfg['clock_id'],cfg['as_of_mono_ns'],cfg['max_age_ns']):return 'STALE_OR_NOT_AVAILABLE',None
 if name=='market_cap' and identity['asset_key'] is None:return 'UNKNOWN_ASSET_MAPPING',None
 expected_subject=('ASSET',identity['asset_key']) if name=='market_cap' else ('MARKET',globals()['identity'](identity))
 if (raw['subject_kind'],raw['subject_id'])!=expected_subject:return 'INVALID_SUBJECT',None
 expect={'quote_turnover':('QUOTE_24H_ROLLING',identity['quote_asset']),'market_cap':('ASSET_MARKET_CAP','USD'),'oi_notional':('QUOTE_OI_NOTIONAL',identity['quote_asset']),'spread_bp':('BBO_SPREAD_BP','BP')}[name]
 if (raw['unit'],raw['currency'])!=expect:return 'INVALID_UNIT',None
 try:return 'KNOWN',dc(raw['value'])
 except (ValueError,ArithmeticError):return 'INVALID_NUMERIC',None
def tiers(values,reverse=True):
 # Ties receive the same tier; no ticker-order-dependent splitting tied values.
 out={};n=len(values)
 for k,v in values.items():
  better=sum((q>v if reverse else q<v) for q in values.values())
  out[k]='HIGH' if better*3<n else 'MID' if better*3<2*n else 'LOW'
 return out
def select(rows,cfg,material):
 needed={'clock_id','as_of_mono_ns','max_age_ns','market_sources','metric_sources','allowed_products','allowed_quotes','frozen_base_assets','frozen_market_keys','max_streams','max_cost_units','max_products_per_asset','timeframe_seconds'}
 need(type(cfg)is dict and set(cfg)==needed,'CONFIG_FIELDS')
 need(type(cfg['as_of_mono_ns'])is int and cfg['as_of_mono_ns']>0 and type(cfg['max_age_ns'])is int and cfg['max_age_ns']>0,'CUTOFF')
 need(all(type(cfg[k])is int and cfg[k]>=0 for k in ('max_streams','max_cost_units','max_products_per_asset')) and type(cfg['timeframe_seconds'])is int and cfg['timeframe_seconds']>=60,'BUDGET')
 need(set(cfg['metric_sources'])==set(FIELDS),'METRIC_SOURCE_CONFIG')
 seen=set();seen_triplet=set();items=[];groups=defaultdict(list)
 for row in rows:
  need(type(row)is dict and set(row)=={'identity','status','status_clock_id','status_received_mono_ns','metrics','cost_units'},'ROW_FIELDS')
  x=row['identity'];id=identity(x);triplet=(x['venue'],x['product'],x['symbol'])
  need(id not in seen and triplet not in seen_triplet,'DUPLICATE_MARKET_IDENTITY');seen.add(id);seen_triplet.add(triplet)
  need(type(row['cost_units'])is int and row['cost_units']>0 and type(row['metrics'])is dict and set(row['metrics'])==set(FIELDS),'ROW_COST_METRICS')
  metric_states={};known={}
  for f in FIELDS:
   status,v=metric(f,row['metrics'][f],x,cfg);metric_states[f]=status
   if v is not None:known[f]=v
  info={'market_id':id,'identity':x,'metric_status':metric_states,'tiers':{f:'N_A' if metric_states[f]=='N_A' else 'UNKNOWN' for f in FIELDS},'cost_units':row['cost_units'],'disposition':'PENDING','compatible_material_ids':[],'execution_authorized':False,'formal_qualification':'NOT_EVALUATED'}
  if x['base_asset'] in cfg['frozen_base_assets'] or id in cfg['frozen_market_keys']:info['disposition']='EXCLUDED_FROZEN_RESEARCH_SCOPE'
  elif x['source_id'] not in cfg['market_sources']:info['disposition']='HOLD_UNAPPROVED_SOURCE'
  elif x['product'] not in cfg['allowed_products'] or x['quote_asset'] not in cfg['allowed_quotes']:info['disposition']='HOLD_MARKET_DOMAIN'
  elif row['status']!='TRADING' or not availability({'clock_id':row['status_clock_id'],'received_mono_ns':row['status_received_mono_ns']},cfg['clock_id'],cfg['as_of_mono_ns'],cfg['max_age_ns']): info['disposition']='HOLD_MARKET_STATUS'
  elif not known:info['disposition']='HOLD_NO_USABLE_METRIC'
  else:groups[(x['venue'],x['product'],x['quote_asset'])].append((info,known))
  items.append(info)
 # Rank independently inside economically comparable venue/product/quote groups.
 for group,zs in groups.items():
  for f in FIELDS:
   ts=tiers({i['market_id']:v[f] for i,v in zs if f in v},reverse=f!='spread_bp')
   for i,v in zs:
    if i['market_id'] in ts:i['tiers'][f]=ts[i['market_id']]
 # Multi-axis buckets, no synthetic aggregate score or cross-unit mixing.
 buckets=defaultdict(deque)
 for group,zs in groups.items():
  for row,_ in sorted(zs,key=lambda t:t[0]['market_id']):
   key=(*group,*(row['tiers'][f] for f in FIELDS));buckets[key].append(row)
 ordered=sorted(buckets,key=lambda k:(tuple(PRIORITY[x] for x in k[3:]),k[:3]))
 remaining=cfg['max_cost_units'];selected=[];asset_counts=defaultdict(int)
 while any(buckets[k] for k in ordered):
  for b in ordered:
   if not buckets[b]:continue
   i=buckets[b].popleft();x=i['identity'];asset=x['asset_key'] or (x['venue'],x['base_asset'])
   if len(selected)>=cfg['max_streams'] or i['cost_units']>remaining:i['disposition']='DEFER_CAPACITY'
   elif asset_counts[asset]>=cfg['max_products_per_asset']:i['disposition']='DEFER_ASSET_DIVERSITY_BUDGET'
   else:
    i['disposition']='RESEARCH_OBSERVATION_PROPOSAL_ONLY';selected.append(i['market_id']);remaining-=i['cost_units'];asset_counts[asset]+=1
    i['compatible_material_ids']=sorted(r['candidate_id'] for r in material if r['timeframe_seconds']==cfg['timeframe_seconds'] and r['product']==x['product'] and x['source_id'] in r['source_ids'])
 return {'schema':'df-fr/research-universe-proposals/v1','selected_market_ids':selected,'rows':sorted(items,key=lambda x:x['market_id']),'budget':{'used_streams':len(selected),'used_cost_units':cfg['max_cost_units']-remaining,'unused_cost_units':remaining,'max_streams':cfg['max_streams'],'max_cost_units':cfg['max_cost_units']},'actual_service_consumption':'NOT_CONNECTED','formal_qualification':'NOT_EVALUATED','real_orders':0}
