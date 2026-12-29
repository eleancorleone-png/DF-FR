import hashlib,json,datetime as D,importlib.util
from pathlib import Path
from df_fr_runtime.contract import digest
R=Path(__file__).resolve().parent;P=Path.home()/'df-fr-fkd-price-action-20261229-private/price-action.py'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def need(x,m):
 if not x:raise ValueError(m)
need(sha(P)=='5f7f9f633dbd68d29f7d62db4344cffcd71a10236582f20d9093d52147b6f4fb','SOURCE_PIN')
spec=importlib.util.spec_from_file_location('existing_price_confirm',P);M=importlib.util.module_from_spec(spec);spec.loader.exec_module(M)
def manifest():
 p=R/'protocol.json';need(sha(p)=='12d2599bad10bc53f150abd0ec6de33bde44f098c3844c0dda8685a21c3453ba','PROTOCOL_PIN');x=json.loads(p.read_bytes());need(x['budget']['candidate_count_per_arm']==len(M.LABELS)==4 and x['prior_window']==20,'CONTRACT');return x
def candidates(context):
 m=manifest();need(context=={'purpose':'SYNTHETIC_RESEARCH_ONLY','period':86400,'domain':'SPOT_STYLE_LONG_CASH_REFERENCE_ONLY','input':'CONTIGUOUS_CLOSED_PRICE','warmup_proved':True},'DOMAIN')
 out=[];parents={}
 for arm in ('SOURCE_EVENT_CATEGORY','RANDOM_EVENT_CATEGORY_CONTROL'):
  for label in M.LABELS:
   d={'manifest_sha256':sha(R/'protocol.json'),'source_code_sha256':sha(P),'arm':arm,'label':label,'parent_id':parents.get(label) if arm!='SOURCE_EVENT_CATEGORY' else None,'lineage_semantics':'MATCHED_CONTROL_REFERENCE_NOT_OBSERVED_EVOLUTION','timeframe_seconds':86400,'input':'CONTIGUOUS_CLOSED_PRICE','target_risk_fraction':'1/4','reference_horizon_intervals':5,'global_lockout_days':5,'qualification':'NOT_EVALUATED','scope':'RESEARCH_ONLY_RETAINED'}
   cid=digest(d)
   if arm=='SOURCE_EVENT_CATEGORY':parents[label]=cid
   out.append({**d,'candidate_id':cid})
 return out
def plan(context,rows):
 cs=candidates(context);need(type(rows)is list and len(rows)>=manifest()['warmup'] and all(type(x)is int and x>0 for x in rows),'SYNTHETIC_CLOSES_ONLY')
 days={D.date(2000,1,1)+i*M.DAY:x for i,x in enumerate(rows)}
 by={(r['arm'],r['label']):r['candidate_id'] for r in cs};last=-100;out=[]
 for i in range(21,len(rows)):
  t=D.date(2000,1,1)+i*M.DAY
  event=M.classify(days,t)
  if event is None or i<last+5:continue
  # Seeded causal label assignment, independent of current/future outcomes.
  j=int(hashlib.sha256((str(manifest()['budget']['seed'])+':'+str(i)).encode()).hexdigest(),16)%len(M.LABELS)
  random_label=M.LABELS[j]
  out.append({'decision_index':i,'future_reference_start_index':i+1,'future_reference_end_index':i+6,'source_candidate_id':by['SOURCE_EVENT_CATEGORY',event],'random_candidate_id':by['RANDOM_EVENT_CATEGORY_CONTROL',random_label],'event_category':event,'random_category':random_label,'scope':'SYNTHETIC_FUTURE_TARGET_PLAN_NOT_FILLED'})
  last=i
 return cs,out
if __name__=='__main__':raise SystemExit('Use verified research driver only')
