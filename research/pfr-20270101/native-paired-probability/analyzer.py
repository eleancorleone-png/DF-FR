"""Pure, strict candidate schema adapter. No filesystem/network and no CLI.
The caller must supply a future separately admitted local custody prefix and
terminal status. Existing five-arm Owner renderer stays unchanged.
"""
import copy,math
import sidecar
def need(v,m):
 if not v:raise ValueError(m)
def prefix(rows,*,module,terminal,expected_locks):
 # rows are exact native tuples (i,index,rx,source_witness,seq,state,receipt,w,dn)
 # with state/receipt already parsed under local authorized caller.
 need(terminal in ('COMPLETE','HOLD','INCOMPLETE') and type(expected_locks)is int and expected_locks>=1,'PFR_TERMINAL')
 P=module.paired;dig=module.dig
 metric={k:P.initial_metric() for k in (*sidecar.CONTROLS,sidecar.EXTRA)}
 pairs={k:{j:P.initial_metric() for j in (k,sidecar.EXTRA)} for k in sidecar.CONTROLS}
 known={};last=None;closed=0;locked=0;mature=0;locked_origins=0;mature_origins=0;final=None
 for ix,row in enumerate(rows):
  need(type(row) in (list,tuple) and len(row)==9,'PFR_COMMIT_SCHEMA')
  i,idx,rx,sw,seq,s,r,w,dn=row
  need(all(type(x)is int for x in (i,idx,rx,sw,seq,w,dn)) and i==50+ix and rx<sw<w<dn,'PFR_COMMIT_WITNESS')
  if last:need(last[1]+1==idx and last[4]<seq and last[8]<rx,'PFR_COMMIT_CAUSAL')
  need(r['record_index']==i and r['decision'] is not None and r['formal_qualification']=='NOT_EVALUATED','PFR_RECEIPT_SCOPE')
  b=r['decision']['lock'];a=r['decision']['pfr01'];f=a['forecasts']
  need(set(a)=={'schema','origin','base_lock_id','source','session','source_receive_mono','cost','risk','forecasts','selected','target','witness','first_next_receive','id'},'PFR_LOCK_SCHEMA')
  need(a['schema']==sidecar.VERSION and a['id']==sidecar.identity(a,dig) and a['base_lock_id']==b['id']==dig({k:v for k,v in b.items() if k!='id'}) and a['origin']==b['origin']==i and a['source_receive_mono']==b['source_receive_mono']==rx and a['source']==b['source'] and a['session']==b['session'] and a['cost']==b['cost'] and a['risk']==b['risk'],'PFR_LOCK_BIND')
  need(a['witness'] is None and a['first_next_receive'] is None and all(b['candidates'].get(cid) is True and v['origin']==i and len(v['origins'])==v['n'] and v['origins']==sorted(set(v['origins'])) and max(v['origins'])<=i-3 for cid,v in f.items()),'PFR_FORECAST_ADMISSION')
  ranks={cid:min(v['increment_vs_cash'],v['min_split_increment']) for cid,v in f.items() if v['eligible']}
  need(a['selected']==max(ranks,key=lambda cid:(ranks[cid],cid),default=None) and a['target']==(a['selected'] is not None),'PFR_SELECTION_BIND')
  locked+=len(f);locked_origins+=bool(f);known[i]=(a,dn,rx)
  q=r['settlement'];need((q is None)==(i<52),'PFR_SETTLEMENT_TIMING')
  if q is not None:
   y=q['pfr01'];old,ow,orr=known[i-2];_,_,first_rx=known[i-1]
   need(set(y)=={'schema','id','base_lock_id','origin','reference_start','reference_end','witness','scores','arm','all_paired'},'PFR_SETTLEMENT_SCHEMA')
   need(y['schema']==sidecar.VERSION and y['id']==old['id'] and y['base_lock_id']==q['lock_id']==old['base_lock_id'] and y['witness']==ow and orr<ow<first_rx<rx and y['origin']==i-2 and y['reference_start']==i-1 and y['reference_end']==i,'PFR_SETTLEMENT_BIND')
   need(y['scores']=={cid:module.pfr.score(v,i-2,q['movement']) for cid,v in old['forecasts'].items()},'PFR_SCORE_BIND')
   mature+=len(y['scores']);mature_origins+=bool(y['scores'])
   vals={**q['paired']['arms'],sidecar.EXTRA:y['arm']}
   need(set(vals)==set(metric) and y['all_paired']==all(v is not None for v in vals.values()) and y['arm']['target']==old['target'],'PFR_ARMS_BIND')
   if y['all_paired'] and metric[sidecar.EXTRA]['count']==closed:
    for k,v in vals.items():P.metric_add(metric[k],v['net'],v['turn'],v['target'])
   for k,ms in pairs.items():
    if vals[k] is not None and ms[sidecar.EXTRA]['count']==closed:
     for z in (k,sidecar.EXTRA):
      v=vals[z];P.metric_add(ms[z],v['net'],v['turn'],v['target'])
   closed+=1
  last=row;final=s
 if terminal=='COMPLETE':need(len(rows)==expected_locks and closed==max(0,expected_locks-2),'PFR_FULL_COUNT')
 else:need(len(rows)<=expected_locks,'PFR_PARTIAL_COUNT')
 if final is None:return {'status':'NO_WITNESSED_PREFIX','qualification':'NOT_EVALUATED','inference':'UNKNOWN'}
 report=sidecar.report(final,P);st=final['pfr01']
 need(st['joint']==metric and st['pairwise']==pairs and report['closed']==closed and report['forecast_locked']==locked and report['forecast_mature']==mature and report['forecast_lock_origins']==locked_origins and report['forecast_mature_origins']==mature_origins,'PFR_REPORT_REPLAY')
 return {'status':'COMPLETE_LOCAL_REFERENCE_ONLY' if terminal=='COMPLETE' else 'PARTIAL_LOCAL_REFERENCE_ONLY','report':report,'qualification':'NOT_EVALUATED','inference':'UNKNOWN'}
