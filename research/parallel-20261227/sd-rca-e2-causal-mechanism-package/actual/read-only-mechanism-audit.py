import pathlib,json,collections
from fractions import Fraction as Q
import os
p=pathlib.Path(os.environ['DF_FR_E2_ACTUAL_ROOT']);tot=collections.Counter();gen=collections.Counter();ids={k:set() for k in ('G0','G1')};by={}
for f in sorted(p.glob('prepare-*.json')):
 x=json.loads(f.read_bytes());key=(x['world'],x['profile']);a=by.setdefault(key,{'dispositions':collections.Counter(),'generation_counts':collections.Counter(),'unique_ids':set(),'eligible':0,'slots':0})
 tot.update(x['counts']);gen.update(x['generator']['counts']);a['dispositions'].update(x['counts']);a['generation_counts'].update(x['generator']['counts']);a['slots']+=1
 for r in x['generator']['attempts']:
  if r['outcome']=='ACCEPTED':ids[x['profile']].add(r['id']);a['unique_ids'].add(r['id'])
 a['eligible']+=sum(o.get('ranking',{}).get('eligible') is True for o in x['outcomes'])
assert sum(tot.values())==sum(gen.values())==9216
by={w+'/'+g:{'dispositions':dict(a['dispositions']),'generation_counts':dict(a['generation_counts']),'unique_accepted_ids':len(a['unique_ids']),'eligible':a['eligible'],'slots':a['slots']}for (w,g),a in by.items()}
SCALE=10**13;metrics={k:[] for k in ('visible','latent')};worst={k:[] for k in metrics};paired=[];coverage=collections.Counter();rowcount=0
for f in sorted(p.glob('validate-ALIGNED-*.json')):
 v=json.loads(f.read_bytes());s=v['segments'];assert len(s)==2
 for a in s:
  obs=a['observations'];lat=a['latent_oracle_only']
  for i in range(6,120):
   z=obs[i-1]['z'];label=lat[i-1];coverage['observed_plus' if z==1 else 'observed_minus' if z==-1 else 'unknown']+=1
   coverage['latent_T' if label=='T' else 'latent_R']+=1;coverage['proxy_matches_latent']+=int((z==1)==(label=='T'))
  u={}
  for kind in metrics:
   m=a['controls'][kind];rr=Q(m['return_exact']);gg=Q(m['gross_mid_return_exact']);ff=Q(m['fee8'],SCALE);ss=Q(m['spread8'],SCALE);assert gg-ff-ss==rr
   u[kind]={'net':rr,'gross':gg,'fee':ff,'spread':ss};metrics[kind].append(m)
  paired.append({k:u['visible'][k]-u['latent'][k] for k in u['visible']});assert paired[-1]['gross']-paired[-1]['fee']-paired[-1]['spread']==paired[-1]['net'];rowcount+=1
 for kind in worst:worst[kind].append(min((a['controls'][kind] for a in s),key=lambda m:Q(m['return_exact'])))
def summarize(xs):
 n=len(xs);rs=[Q(m['return_exact']) for m in xs];gs=[Q(m['gross_mid_return_exact']) for m in xs];fee=[Q(m['fee8'],SCALE) for m in xs];spread=[Q(m['spread8'],SCALE) for m in xs]
 return {'segments':n,'mean_net_exact':str(sum(rs)/n),'mean_gross_mid_exact':str(sum(gs)/n),'mean_fee_exact':str(sum(fee)/n),'mean_spread_exact':str(sum(spread)/n),'positive_net_count':sum(x>0 for x in rs),
 'order_count':sum(m['order_count'] for m in xs),'filled_order_count':sum(m['filled_order_count'] for m in xs),'zero_fill_count':sum(m['zero_fill_count'] for m in xs),'partial_fill_count':sum(m['partial_fill_count'] for m in xs),'residual_nonzero_paths':sum(m['residual_base_lot']!=0 for m in xs),'residual_base_lot_total':sum(m['residual_base_lot'] for m in xs),'exposure_rows':sum(m['exposure_rows'] for m in xs)}
out={'scope':'POSTHOC_STORED_E2_METRICS_ONLY_NO_NEW_SCORING','attempt_dispositions':dict(tot),'generation_counts':dict(gen),'unique_AST_ids_by_profile':{k:len(v) for k,v in ids.items()},'by_world_profile':by,
'aligned_controls':{k:{'all_segments':summarize(metrics[k]),'worst_net_segment_per_slot':summarize(worst[k])}for k in metrics},
'aligned_visible_minus_latent_paired_segment_mean_exact':{k:str(sum(x[k] for x in paired)/len(paired))for k in paired[0]},'paired_segments':rowcount,'state_coverage_previous_bar':dict(coverage),'state_decision_rows':114*rowcount,'no_recompute':True}
print(json.dumps(out))
