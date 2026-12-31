"""Pure future technical admission math. No market IO, local proof reads or CLI.
This is a supplemental guard for C02's existing source verifier, not authority.
"""
import re
VERSION='PFR02_E01_B_BASE191_ADMISSION_V1'
ROTATE_S=23*3600
SOURCE_CAPACITY=100000
WARMUP=50 # source snapshot, of which 49 exposed warmup retained
FRESH=191
CHILD_S=191*60+600
OUTER_S=12090
def need(x,s):
 if not x:raise ValueError(s)
def integer(x):return type(x)is int and x>=0
def check(prior,epoch,source,snap,cut_ns):
 """Inputs are private technical descriptors emitted by separately reviewed
 authentic local readers. This pure function cannot attest provenance itself.
 Never supply C01/C02 raw values; close labels are source-internal monotonic
 identifiers, not physical cross-clock latency or financial information.
 """
 need(type(prior)is dict and prior.get('independent_terminal')=='PASS_ACTUAL_C02_COLD_REFERENCE_ONLY'
      and prior.get('started_once') is True and prior.get('terminal_success') is True
      and prior.get('active') is False and prior.get('locks')==191 and type(prior.get('locks'))is int
      and prior.get('mature')==189 and type(prior.get('mature'))is int,'PRIOR_C02_CLOSURE')
 need(type(epoch)is dict and all(epoch.get(k) for k in ('boot','invocation','source_identity'))
      and integer(epoch.get('pid')) and epoch['pid']>0 and integer(epoch.get('start_mono_ns')),'EPOCH')
 need(type(source)is dict and source.get('active') is True and source.get('hold') is False
      and source.get('boot')==epoch['boot'] and source.get('invocation')==epoch['invocation']
      and source.get('identity')==epoch['source_identity']==prior.get('source_identity'),'SOURCE_AUTHORITY')
 for k in ('connected_mono_ns','total_observations','generation','segment','latest_source_index'):
  need(integer(source.get(k)),'SOURCE_TECHNICAL')
 need(integer(cut_ns) and epoch['start_mono_ns']<=source['connected_mono_ns']<cut_ns and source['generation']>0 and source['segment']>0 and 1<=source['latest_source_index']<=source['total_observations'],'CLOCK')
 # Full existing systemd wrapper bound plus exact natural source 23h cutoff.
 remaining=source['connected_mono_ns']+ROTATE_S*10**9-cut_ns
 need(remaining>=OUTER_S*10**9,'ROTATION_RUNWAY')
 # 191 next closed rows plus final guard headroom.
 need(SOURCE_CAPACITY-source['total_observations']>=FRESH+1,'JOURNAL_HEADROOM')
 need(type(snap)is list and len(snap)==WARMUP,'WARMUP_COUNT')
 for r in snap:
  need(type(r)is dict and set(r)=={'generation','segment','index','seq','open_ms','received_mono_ns','witness_mono_ns'} and all(integer(v) for v in r.values()),'ROW_SHAPE')
  need((r['generation'],r['segment'])==(source['generation'],source['segment']) and r['index']>0 and r['seq']>0 and r['open_ms']%60000==0 and r['received_mono_ns']>source['connected_mono_ns'] and r['received_mono_ns']<r['witness_mono_ns']<=cut_ns,'ROW_SCOPE')
 for a,b in zip(snap,snap[1:]):
  need(b['index']==a['index']+1 and b['seq']>a['seq'] and b['open_ms']==a['open_ms']+60000 and b['received_mono_ns']>a['witness_mono_ns'],'WARMUP_CONTINUITY')
 need(snap[-1]['index']==source['latest_source_index'],'FRESH_CURSOR')
 need(integer(prior.get('last_source_open_ms')) and integer(prior.get('last_generation')) and integer(prior.get('last_source_index')),'PRIOR_CUT')
 # Strictly no exposed prior C02 rows even for warmup. Same instrument
 # exchange-internal bar open labels are comparable across generations.
 need(snap[0]['open_ms']>prior['last_source_open_ms'],'NO_OVERLAP_PRIOR_C02')
 if source['generation']==prior['last_generation']:
  need(snap[0]['index']>prior['last_source_index'],'NO_OVERLAP_PRIOR_INDEX')
 else:need(source['generation']>prior['last_generation'],'GENERATION_REWIND')
 return {'status':'SYNTHETIC_TECHNICAL_ADMISSION_ONLY','fresh_locks':FRESH,'mature_target':FRESH-2,'child_seconds':CHILD_S,'outer_seconds':OUTER_S,'scope':'REFERENCE_ONLY_NOT_FORMAL_QUALIFICATION'}
