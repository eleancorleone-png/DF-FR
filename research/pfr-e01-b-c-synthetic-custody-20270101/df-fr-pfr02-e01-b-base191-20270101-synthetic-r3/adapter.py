"""Three cost scenarios over independent pinned native minute consumers.
Synthetic-only. This is not authorization, an actual source adapter, or a fee estimate.
"""
from pathlib import Path
import copy,hashlib,types,math,time
from decimal import Decimal
H=Path.home();PARENT=H/'df-fr-base-spot-observer-long-r1r2-cohort02-20270101-private/observer.py'
PIN='515787b03b31d7ce3186843e9f9fadacb21ad28f7050d8d4966488771ca7e1e5'
RATES=('original_50bp_traded_notional','fee_only_10bp_traded_notional','conservative_total_predeclared')
VERSION='PFR02_E01_B_COST_PAIRED_V1'
def need(v,s):
 if not v:raise ValueError(s)
def observer():
 need(PARENT.is_file() and not PARENT.is_symlink() and PARENT.resolve()==PARENT,'PARENT_PATH')
 s=PARENT.read_bytes();need(hashlib.sha256(s).hexdigest()==PIN,'PARENT_PIN')
 m=types.ModuleType('pfr02_pinned_parent');m.__file__=str(PARENT)
 exec(compile(s,'pinned-native-parent','exec'),m.__dict__)
 return m
def config(conservative_bps, *, synthetic_equal_control=False):
 # Every binary long/cash switch has L1 turnover 2. The per-leg model
 # multiplier is half the quoted traded-notional rate. The conservative
 # A result has not been supplied; caller must declare synthetic value.
 need(type(conservative_bps)is int and 10<=conservative_bps<=1000,'SYNTHETIC_COST_PARAMETER')
 need(type(synthetic_equal_control)is bool,'SYNTHETIC_CONTROL_PARAMETER')
 bps=(50,50 if synthetic_equal_control else 10,conservative_bps)
 return {'schema':VERSION,'scope':'SYNTHETIC_ONLY','cost_basis':'BINARY_ONE_WAY_RISK_NOTIONAL_EQ_L1_DIV_2',
         'quoted_bps':dict(zip(RATES,bps)),
         'fee_multiplier':{a:float(Decimal(b)/Decimal(20000)) for a,b in zip(RATES,bps)},
         'conservative_total_status':'SYNTHETIC_PLACEHOLDER_NOT_A_RESULT','synthetic_equal_control':synthetic_equal_control}
A4_SCOPE='A4_HYPOTHETICAL_CONSERVATIVE_25BP_NOT_MEASURED'
def actual_reference_config():
 bps=(50,10,25)
 return {'schema':VERSION,'scope':'REFERENCE_ONLY','cost_basis':'BINARY_ONE_WAY_RISK_NOTIONAL_EQ_L1_DIV_2',
         'quoted_bps':dict(zip(RATES,bps)),
         'fee_multiplier':{a:float(Decimal(b)/Decimal(20000)) for a,b in zip(RATES,bps)},
         'conservative_total_status':A4_SCOPE,'synthetic_equal_control':False,
         'fee_only_status':'NOMINAL_FEE_ONLY_NOT_EXECUTION_ESTIMATE',
         'original_status':'ORIGINAL_MODEL_ASSUMPTION_NOT_MEASURED'}
def _build(cfg,max_bars,actual=False):
 o=observer();o.MAX_REFERENCE_BARS=max_bars;modules={}
 for a in RATES:
  m=o.build_consumer(actual);rate=cfg['fee_multiplier'][a]
  m.COST=rate;m.strategy.COST=rate
  need(m.COST==m.strategy.COST==rate,'COST_BIND')
  modules[a]=m
 need(len({id(m.strategy) for m in modules.values()})==3 and len({id(m.env) for m in modules.values()})==3,'ISOLATED_STATES')
 return CostConsumer(cfg,modules,max_bars),o
def build(conservative_bps, *, max_bars=79, synthetic_equal_control=False):
 need(max_bars in (79,120,240) and type(max_bars)is int,'SYNTHETIC_WINDOW')
 return _build(config(conservative_bps,synthetic_equal_control=synthetic_equal_control),max_bars)
def build_actual_reference(authorized_cost_config):
 # Builds local pure compute only; observer.py future root proof is mandatory
 # before any actual source access. Cannot choose costs dynamically.
 cfg=actual_reference_config()
 need(authorized_cost_config==cfg,'ACTUAL_COST_PREDECLARATION')
 return _build(cfg,240,True)[0]
class CostConsumer:
 def __init__(self,cfg,modules,max_bars):
  self.cfg=copy.deepcopy(cfg);self.modules=modules;self.max_bars=max_bars
  self.r3=modules[RATES[0]].r3
 def advance(self,state,e):
  if state is None:
   s={'schema':VERSION,'config':copy.deepcopy(self.cfg),'states':{a:None for a in RATES},'process_cpu_ns':{a:0 for a in RATES}}
  else:
   need(state['schema']==VERSION and state['config']==self.cfg and set(state['states'])==set(RATES) and set(state['process_cpu_ns'])==set(RATES) and all(type(v)is int and v>=0 for v in state['process_cpu_ns'].values()),'CONFIG_STATE')
   s=copy.deepcopy(state)
  i=e['record_index'];need(type(i)is int and 1<=i<=self.max_bars,'BOUND')
  receipts={}
  for a,m in self.modules.items():
   rate=self.cfg['fee_multiplier'][a];need(m.COST==m.strategy.COST==rate,'COST_RUNTIME_BIND')
   start_cpu=time.process_time_ns();p=m.advance(s['states'][a],copy.deepcopy(e));elapsed=time.process_time_ns()-start_cpu
   need(elapsed>=0,'CPU_CLOCK');s['process_cpu_ns'][a]+=elapsed
   q=p['state'];rr=p['receipt'];need(q['paired']['fee']==rate and len(q['rows'])==i and q['source']==e['source'] and q['session']==e['session_id'],'ARM_SCOPE')
   if i>=50:
    lock=rr['decision']['lock'];need(lock['cost']==rate and lock['origin']==i and lock['source_receive_mono']==e['received_mono_ns'] and lock['witness'] is None,'ARM_LOCK')
    expected=2 if (i-50)%5==0 else 0
    need(len(rr['decision']['proposal_attempts'])==expected and len(q['population'])<=16,'SEARCH_ATTEMPT_BUDGET')
   else:need(rr['decision'] is None,'PREHEAT_ONLY')
   if i>=52:
    z=rr['settlement'];need(z['origin']==i-2 and z['reference_start']==i-1 and z['reference_end']==i and z['cost']==rate,'ARM_SETTLE')
   else:need(rr['settlement'] is None,'IMMATURE')
   s['states'][a]=q;receipts[a]=rr
  # Atomic all-scenario decision/settlement in the existing native one-row DB.
  # Any individual failure raises before returning and no partial arm is committed.
  r={'schema':VERSION,'scope':self.cfg['scope'],'record_index':i,'config':copy.deepcopy(self.cfg),
     'decision':None if i<50 else {a:receipts[a]['decision'] for a in RATES},
     'settlement':None if i<52 else {a:receipts[a]['settlement'] for a in RATES},
     'real_orders':0,'actual_fills':0,'formal_qualification':'NOT_EVALUATED'}
  return {'state':s,'receipt':r}
 def report(self,state):
  need(state['schema']==VERSION and state['config']==self.cfg,'REPORT_CONFIG')
  reports={a:self.modules[a].paired.report(state['states'][a]['paired']) for a in RATES}
  closed={q['closed_decisions'] for q in reports.values()};pending={q['pending'] for q in reports.values()}
  need(len(closed)==len(pending)==1,'UNEQUAL_CLOCKS')
  n=next(iter(closed))
  # Primary treatment comparison is adaptive-to-adaptive, all three same
  # matured origins. Other native arms remain independent secondary controls;
  # their own truncation does not eliminate a complete adaptive comparison.
  adaptive={}
  for a,q in reports.items():
   st=state['states'][a]['paired']['arms']['adaptive']
   need(st['complete'] is True and st['count']==n,'ADAPTIVE_PATH_INCOMPLETE')
   adaptive[a]=self.modules[a].paired.metric_summary(st)
  return {'status':'MATCHED_SYNTHETIC_COST_TREATMENTS' if self.cfg['scope']=='SYNTHETIC_ONLY' else 'MATCHED_REFERENCE_COST_TREATMENTS','closed':n,'pending':next(iter(pending)),
          'common_adaptive_mature':n,'adaptive_reports':adaptive,
          'secondary_all_arm_common_prefix':min(q['all_arm_paired_prefix'] for q in reports.values()),
          'scenario_reports':reports,'formal_qualification':'NOT_EVALUATED','inference':'UNKNOWN'}
