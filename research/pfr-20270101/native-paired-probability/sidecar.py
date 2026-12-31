"""Additional paired arm. No IO; share exact source, population and native step.
Original decision id, original five-arm ledger, generation and feedback unchanged.
"""
import copy
VERSION='PFR01_NATIVE_PAIRED_V1'
EXTRA='probability_adaptive'
CONTROLS=('adaptive','fixed','static','random','cash')
def need(v,m):
 if not v:raise ValueError(m)
def new(paired):
 return {'schema':VERSION,'route':{'weights':[0.,1.],'wealth':1.},'pending':{},'last_lock':None,'last_settled':None,'closed_count':0,'joint':{k:paired.initial_metric() for k in (*CONTROLS,EXTRA)},'pairwise':{k:{j:paired.initial_metric() for j in (k,EXTRA)} for k in CONTROLS},'forecast_locked':0,'forecast_mature':0,'forecast_lock_origins':0,'forecast_mature_origins':0}
def identity(lock,dig):
 return dig({k:v for k,v in lock.items() if k not in ('id','witness','first_next_receive')})
def prepare(s,base,snap,history,econ,distance,policy,paired,dig):
 st=s.setdefault('pfr01',new(paired));i=base['origin']
 need(st['schema']==VERSION and (st['last_lock'] is None or i==st['last_lock']+1),'PFR_LOCK_SEQ')
 need(base['witness'] is None and base['id']==dig({k:v for k,v in base.items() if k!='id'}),'PFR_BASE_ID')
 ff={}
 for cid,target in base['candidates'].items():
  if target is not True or not s['book'][cid].get('complete',True):continue
  past=[{'origin':x['origin'],'movement':x['movement']} for x in history if x['candidate_id']==cid and x['target'] is True and (d:=distance(snap,s['snapshots'][str(x['origin'])])) is not None and d<=2]
  f=policy.forecast(econ,st['route']['weights'],base['cost'],i,past)
  if f is not None:ff[cid]=f
 ranks={cid:min(f['increment_vs_cash'],f['min_split_increment']) for cid,f in ff.items() if f['eligible']}
 winner=max(ranks,key=lambda cid:(ranks[cid],cid),default=None)
 lock={'schema':VERSION,'origin':i,'base_lock_id':base['id'],'source':base['source'],'session':base['session'],'source_receive_mono':base['source_receive_mono'],'cost':base['cost'],'risk':base['risk'],'forecasts':ff,'selected':winner,'target':winner is not None,'witness':None,'first_next_receive':None}
 lock['id']=identity(lock,dig);st['pending'][str(i)]=copy.deepcopy(lock);st['last_lock']=i;st['forecast_locked']+=len(ff);st['forecast_lock_origins']+=bool(ff)
 return lock
def witness(s,i,baseid,w,rx,dig):
 st=s['pfr01'];p=st['pending'][str(i)]
 need(p['id']==identity(p,dig) and p['base_lock_id']==baseid and p['witness'] is None and p['first_next_receive'] is None,'PFR_WITNESS_BIND')
 need(type(w)is int and type(rx)is int and p['source_receive_mono']<w<rx,'PFR_WITNESS_CLOCK')
 p['witness']=w;p['first_next_receive']=rx
def settle(s,base,row,start_rx,end_rx,step,policy,paired,dig):
 st=s['pfr01'];i=base['origin'];p=st['pending'][str(i)]
 need(p['id']==identity(p,dig) and p['base_lock_id']==base['id']==row['lock_id'] and p['source']==row['source'] and p['session']==row['session'] and p['cost']==row['cost'],'PFR_SETTLE_BIND')
 need(p['witness']==base['witness'] and p['source_receive_mono']<p['witness']<start_rx==p['first_next_receive']<end_rx,'PFR_SETTLE_CLOCK')
 need(row['reference_start']==i+1 and row['reference_end']==i+2 and (st['last_settled'] is None or i==st['last_settled']+1) and i==min(map(int,st['pending'])),'PFR_SETTLE_SEQ')
 st['route'],q=step(st['route'],p['target'],row['movement'])
 extra={**q,'wealth':st['route']['wealth']}
 allarms={**row['paired']['arms'],EXTRA:extra}
 need(set(allarms)==set((*CONTROLS,EXTRA)),'PFR_ARM_SCHEMA')
 closed=st['closed_count']
 if all(v is not None for v in allarms.values()) and st['joint'][EXTRA]['count']==closed:
  for k,v in allarms.items():paired.metric_add(st['joint'][k],v['net'],v['turn'],v['target'])
 for k,m in st['pairwise'].items():
  if allarms[k] is not None and m[EXTRA]['count']==closed:
   for z in (k,EXTRA):
    v=allarms[z];paired.metric_add(m[z],v['net'],v['turn'],v['target'])
 scores={cid:policy.score(f,i,row['movement']) for cid,f in p['forecasts'].items()}
 st['closed_count']+=1;st['last_settled']=i;del st['pending'][str(i)]
 st['forecast_mature']+=len(scores);st['forecast_mature_origins']+=bool(scores)
 return {'schema':VERSION,'id':p['id'],'base_lock_id':base['id'],'origin':i,'reference_start':i+1,'reference_end':i+2,'witness':p['witness'],'scores':scores,'arm':extra,'all_paired':all(v is not None for v in allarms.values())}
def report(s,paired):
 st=s['pfr01'];need(st['schema']==VERSION and st['closed_count']==s['paired']['closed_count'],'PFR_REPORT_SCHEMA')
 joint=st['joint'];n=joint[EXTRA]['count']
 need(all(m['count']==n for m in joint.values()),'PFR_JOINT_COUNT')
 need(set(st['pending'])==set(s['pending']) and st['forecast_locked']-st['forecast_mature']==sum(len(p['forecasts']) for p in st['pending'].values()),'PFR_PENDING_COUNTS')
 arms={k:paired.metric_summary(v) for k,v in joint.items()};pw={}
 for k,m in st['pairwise'].items():
  a,b=(paired.metric_summary(m[j]) for j in (k,EXTRA))
  need(a['intervals']==b['intervals'],'PFR_PAIR_COUNT')
  pw[k]={'paired_prefix':a['intervals'],'arms':{k:a,EXTRA:b},'probability_minus_control_compounded':b['net_compounded']-a['net_compounded'] if a['intervals'] else None}
 return {'schema':VERSION,'closed':st['closed_count'],'all_arm_paired_prefix':n,'pending':len(st['pending']),'forecast_locked':st['forecast_locked'],'forecast_mature':st['forecast_mature'],'forecast_lock_origins':st['forecast_lock_origins'],'forecast_mature_origins':st['forecast_mature_origins'],'arms':arms,'pairwise':pw,'qualification':'NOT_EVALUATED','inference':'UNKNOWN'}
