"""Actual public order-page sequence and execution linkage; unknown opening state stays unknown."""
import hashlib,json,collections,bisect,statistics
from pathlib import Path
from decimal import Decimal as D
P=Path(__file__).resolve().parent;R=P/'kraken-public-order-continuation-private'
S=1797681600000;E=S+10000
def load(p,pin):
 b=p.read_bytes();assert hashlib.sha256(b).hexdigest()==pin;j=json.loads(b,parse_float=D);assert j['len']==len(j['elements']);return j
order_base=load(P/'kraken-m2-orders-private.json','e369e699a8c01592afb93c08d299b1e6c1599058056291ba0c3ec8fc75877d20')
fills=load(P/'kraken-m2-executions-private.json','a8659ce2874d33d572128c489c4d6087ee2a5317d5e33a992c8d9f6cad54f8d9')['elements']
marks=load(P/'kraken-m2-price-private.json','5d02e4dd4d9050430dcd680f93c45f1aae9d6315aad8ddbf6de83bce251992c4')['elements']
m=json.loads((R/'manifest.json').read_bytes())
events=list(order_base['elements']);n=0
for page in m['pages']:
 j=load(R/page['file'],page['sha256']);assert len(j['elements'])==page['rows'];events.extend(j['elements']);n+=len(j['elements'])
assert len(events)==m['total_unique_events'] and len(events)==1000+n
assert all(S<=e['timestamp']<E for e in events+fills+marks)
assert len({(x['uid'],x['timestamp'],str(x['event'])) for x in events})==len(events)
assert [x['timestamp'] for x in events]==sorted(x['timestamp'] for x in events)
counts=collections.Counter();placed=collections.defaultdict(list);states=collections.defaultdict(list)
def validate_order(o):
 assert o['tradeable'].upper()=='PF_XBTUSD' and D(o['quantity'])>=0 and o['direction'] in ('Buy','Sell')
for x in events:
 typ=next(iter(x['event']));z=x['event'][typ];t=x['timestamp'];counts[typ]+=1
 if typ=='OrderPlaced':
  o=z['order'];validate_order(o);placed[o['uid']].append(t);states[o['uid']].append((t,typ,o))
 elif typ=='OrderUpdated':
  a,b=z['oldOrder'],z['newOrder'];validate_order(a);validate_order(b)
  if a['uid']==b['uid']:counts['same_edit_uid']+=1
  else:counts['edit_uid_changed']+=1
  if any(v<t for v in placed[a['uid']]):counts['update_known_strict_prior_placement']+=1
  elif t in placed[a['uid']]:counts['update_same_ms_placement_unknown_order']+=1
  else:counts['update_prior_placement_unobserved']+=1
  states[b['uid']].append((t,typ,b))
 elif typ=='OrderCancelled':
  o=z['order'];validate_order(o)
  if any(v<t for v in placed[o['uid']]):counts['cancel_known_strict_prior_placement']+=1
  elif t in placed[o['uid']]:counts['cancel_same_ms_placement_unknown_order']+=1
  else:counts['cancel_prior_placement_unobserved']+=1
  states[o['uid']].append((t,typ,o))
 elif typ=='OrderRejected':pass
 else:counts['unhandled_event_kind']+=1
full=m['status']=='LISTING_EXHAUSTED'
boundary=E if full else events[-1]['timestamp']
for x in fills:
 y=x['event']['Execution']['execution'];t=x['timestamp']
 a,b=y['makerOrder'],y['takerOrder'];validate_order(a);validate_order(b)
 q,p=D(y['quantity']),D(y['price']);assert q>0 and p>0 and a['direction']!=b['direction']
 assert a['limitPrice'] is not None and D(a['limitPrice'])==p and abs(D(y['usdValue'])-q*p)<=D('.01')
 counts['actual_execution_value_link_checks']+=3
 if t>=boundary:counts['fill_outside_strict_order_coverage']+=1;continue
 counts['fills_in_strict_order_coverage']+=1
 for role,o in [('maker',a),('taker',b)]:
  pp=placed.get(o['uid'],[])
  if any(s<t for s in pp):counts[role+'_strict_prior_placement']+=1
  elif t in pp:counts[role+'_same_ms_placement_unknown_order']+=1
  else:counts[role+'_placement_unobserved']+=1
  z=[(u,k,v) for u,k,v in states.get(o['uid'],[]) if u<t]
  if z:
   latest=max(u for u,k,v in z);rows=[(k,v) for u,k,v in z if u==latest]
   if len(rows)==1:
    k,v=rows[0];counts[role+'_unique_prior_state']+=1
    if k=='OrderCancelled':counts[role+'_prior_state_cancelled']+=1
    if v['direction']==o['direction'] and v.get('limitPrice')==o.get('limitPrice'):counts[role+'_prior_state_side_limit_match']+=1
   else:counts[role+'_prior_state_tie_unresolved']+=1
  else:counts[role+'_no_prior_state']+=1
markts=[x['timestamp'] for x in marks];errs=[]
for x in fills:
 y=x['event']['Execution']['execution'];idx=bisect.bisect_left(markts,x['timestamp'])-1
 if idx>=0:
  mp=D(marks[idx]['event']['MarkPriceChanged']['price']);errs.append(abs(D(y['markPrice'])/mp-1)*10000)
r={'status':'L1_ACTUAL_OFFICIAL_LISTING_EXHAUSTED' if full else 'L1_PARTIAL_PUBLIC_LISTING_HOLD','original_rows':1000,'extra_rows':n,'total_unique_orders':len(events),'extra_pages':len(m['pages']),'terminal_continuation_absent':full,'field_counts':dict(counts),'actual_execution_rows':len(fills),'actual_mark_rows':len(marks),'strict_mark_prior_matches':len(errs),'strict_mark_median_difference_bps':float(statistics.median(errs)) if errs else None,'source_manifest_sha256':hashlib.sha256((R/'manifest.json').read_bytes()).hexdigest(),'scope':'Documented public page cursor continued within same exact ten-second request. Exhausted return listing means no reported continuation, not proof matching engine event completeness. Prior unobserved orders, same-ms ordering, initial full state and receive timestamps unknown; no reconstruction of full hidden book, trade execution or real queue.' ,'raw_rows_public':0,'real_orders':0,'formal_stage_A':'HOLD'}
print(json.dumps(r,sort_keys=True,indent=2))
