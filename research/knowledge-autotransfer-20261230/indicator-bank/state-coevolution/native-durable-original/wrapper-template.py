from pathlib import Path
from dataclasses import dataclass
import hashlib,json
from .contract import canonical,digest
from .research_experiment import ExperimentSpec,ResearchExperimentError
from .online_fixture import checkpoint
ROOT=Path(__file__).resolve().parent/'online_fixture'
SCHEMA='df-fr/fixed-online-checkpoint/v0.1'; EXP='ONLINE_CHECKPOINT_SYNTHETIC_V1'; SCOPE='SYNTHETIC_ONLINE_CHECKPOINT_ONLY'; ADAPTER='fixed_online_checkpoint_v1'
BUDGET={'steps':19,'first':63,'last':81,'seed':3031,'fee':0.0025}
def need(ok,why):
 if not ok:raise ResearchExperimentError(why)
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
ORACLE_SHA='ORACLE_PIN';CHECKPOINT_SHA='CHECKPOINT_PIN'
def pin():
 need(h(ROOT/'checkpoint.py')==CHECKPOINT_SHA and h(ROOT/'checkpoint-oracles.json')==ORACLE_SHA,'CHECKPOINT_RESOURCE_PIN')
 for k in checkpoint.FILES:checkpoint.raw(k)
def oracles():
 pin();return json.loads((ROOT/'checkpoint-oracles.json').read_bytes())
def module_sha():return h(Path(__file__))
def obj(step):
 need(type(step)is int and 0<=step<19,'CHECKPOINT_STEP')
 return {'schema':SCHEMA,'experiment_id':EXP,'run_id':f'checkpoint-{step:02d}','branch':'B','scope':SCOPE,'adapter':ADAPTER,'protocol_sha256':digest({'budget':BUDGET,'oracle':ORACLE_SHA,'checkpoint':CHECKPOINT_SHA,'source':checkpoint.FILES}),'implementation_sha256':module_sha(),'seed':3031,'seed_version':'ONLINE_3031_FIXED','budget_version':'ONLINE_19_CHECKPOINTS','budget_sha256':digest(BUDGET)}
@dataclass(frozen=True)
class CheckpointSpec(ExperimentSpec):
 @property
 def step(self):return int(self.run_id[-2:])
 @property
 def market_id(self):return 'SYNTHETIC.ONLINE'
 def plan(self):
  return {**super().plan(),'scope':SCOPE,'adapter':ADAPTER,'step':self.step,'decision_eligible':False}
def parse_obj(o):
 pin()
 need(type(o)is dict and isinstance(o.get('run_id'),str) and o['run_id'].startswith('checkpoint-'),'CHECKPOINT_SPEC')
 step=int(o['run_id'][-2:]);v=obj(step);need(canonical(o)==canonical(v),'CHECKPOINT_SPEC')
 return CheckpointSpec(EXP,v['run_id'],'B',v['protocol_sha256'],v['implementation_sha256'],3031,v['seed_version'],v['budget_version'],v['budget_sha256'],digest(v))
def capture(protocol,implementation,seed,seed_version,budget_version,budget_sha):
 # Step identity is explicitly selected by the named synthetic CLI entry.
 need(False,'CHECKPOINT_STEP_ADMISSION_REQUIRED')
def _wrap(s,r):
 need(type(r)is dict and r['step']==s.step and digest(r)==oracles()[s.step],'CHECKPOINT_ORACLE')
 return {'status':'COMPLETED_FIXED_SYNTHETIC_ONLINE_CHECKPOINT',**s.plan(),'result':r,'result_sha256':digest(r)}
def verified_receipt(s,r):
 try:return type(s)is CheckpointSpec and canonical(r)==canonical(_wrap(s,r['result']))
 except (ValueError,TypeError,KeyError,OSError):return False
def parent(db,s):
 if s.step==0:return None
 v=obj(s.step-1);sp=parse_obj(v);key=digest([EXP,'B',v['run_id']])
 row=db.execute('SELECT t.spec_sha,t.payload,t.state,r.result,r.result_sha FROM tasks t LEFT JOIN receipts r USING(task_key) WHERE task_key=?',(key,)).fetchone()
 need(row is not None and row[2]=='COMPLETED','PARENT_NOT_COMMITTED')
 need(row[0]==sp.spec_sha256 and row[1]==canonical(v),'PARENT_SPEC_BIND')
 old=json.loads(row[3]);need(canonical(old)==row[3] and digest(old)==row[4] and verified_receipt(sp,old),'PARENT_RECEIPT_BIND')
 return old['result']
def compute(s,prior):
 pin()
 need((prior is None and s.step==0) or (prior is not None and s.step>0 and digest(prior)==oracles()[s.step-1]),'CHECKPOINT_PREDECESSOR')
 _,r=checkpoint.advance(checkpoint.bundle(),s.step,prior)
 pin();return _wrap(s,r)
def run(s):raise ResearchExperimentError('CHECKPOINT_WORKER_PARENT_REQUIRED')
