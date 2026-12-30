from dataclasses import dataclass
from pathlib import Path
import hashlib,json,sys
from .contract import canonical,digest
from .research_experiment import ExperimentSpec,ResearchExperimentError
ROOT=Path('/home/northstarlab/df-fr-daily-native-admission-20261230-private')
MODE='NATIVE_VERIFIED_FIRST_ONLY'
SOURCE_PIN=None
PINS=SOURCE_CODE_PINS
SCHEMA='df-fr/native-dynamic-daily-prepare/v0.1'
EXP='NATIVE_DAILY_DYNAMIC_PREPARE'
ADAPTER='native_daily_prepare_v1'
def need(v,e):
 if not v:raise ResearchExperimentError(e)
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pin():
 for n,v in PINS.items():need(h(ROOT/n)==v and not (ROOT/n).is_symlink(),'SOURCE_PIN')
def mods():
 pin();sys.path.insert(0,str(ROOT));import bridge_r4r1 as bridge,prepare,dual,source_verifier_r4r1 as source_verifier
 for mod,n in ((bridge,'bridge_r4r1.py'),(prepare,'prepare.py'),(dual,'dual.py'),(source_verifier,'source_verifier_r4r1.py')):need(Path(mod.__file__).resolve()==(ROOT/n).resolve(),'MODULE_LOCATION')
 return bridge,source_verifier
def load_source():
 bridge,verifier=mods()
 if MODE=='SYNTHETIC_NATIVE_DYNAMIC_PROOF_ONLY':
  r,raw=verifier.obj(ROOT/'synthetic-receipt.json');need(hashlib.sha256(raw).hexdigest()==SOURCE_PIN and r['binding']['clock_state']=='ARTIFICIAL_ARRIVAL_ONLY','FIXED_SYNTHETIC_SOURCE')
  return r,SOURCE_PIN,r['binding']
 # Remains not enabled by this build; actual source requires independent approved source lock and closure authority.
 need(MODE=='NATIVE_VERIFIED_FIRST_ONLY','SOURCE_MODE')
 return verifier.verify_actual_first()
def obj(w,m):
 need(type(w)is int and type(m)is int,'DECISION_CLOCK_TYPE')
 receipt,pin,b=load_source();last=receipt['live'][-1]
 need(len(receipt['live'])==1 and last['commit_wall_ms']<w and last['commit_mono_ns']<m,'DECISION_AFTER_SOURCE')
 return {'schema':SCHEMA,'experiment_id':EXP,'run_id':'first-live-prepare','branch':'B','scope':MODE,'adapter':ADAPTER,'protocol_sha256':digest({'source_pin':pin,'code':PINS,'mode':MODE}),'implementation_sha256':h(Path(__file__)),'seed':3031,'seed_version':'ONLINE_FIXED_SEED','budget_version':'ONE_PREPARE_REFERENCE_ONLY','budget_sha256':digest({'live':1,'proposals':2}),'decision_wall_ms':w,'decision_mono_ns':m,'source_receipt_sha256':pin}
@dataclass(frozen=True)
class DynamicPrepareSpec(ExperimentSpec):
 decision_wall_ms:int
 decision_mono_ns:int
 source_receipt_sha256:str
 @property
 def market_id(self):return 'REFERENCE_ONLY.DAILY'
 def plan(self):
  return {**super().plan(),'scope':MODE,'adapter':ADAPTER,'decision_wall_ms':self.decision_wall_ms,'decision_mono_ns':self.decision_mono_ns,'source_receipt_sha256':self.source_receipt_sha256,'decision_eligible':False}
def parse_obj(o):
 v=obj(o['decision_wall_ms'],o['decision_mono_ns']);need(canonical(v)==canonical(o),'DYNAMIC_PREPARE_SPEC')
 return DynamicPrepareSpec(EXP,v['run_id'],'B',v['protocol_sha256'],v['implementation_sha256'],v['seed'],v['seed_version'],v['budget_version'],v['budget_sha256'],digest(v),v['decision_wall_ms'],v['decision_mono_ns'],v['source_receipt_sha256'])
def run(s):
 need(type(s)is DynamicPrepareSpec,'PREPARE_SPEC')
 receipt,pin,b=load_source();need(pin==s.source_receipt_sha256,'SOURCE_RECEIPT_BIND')
 bridge,_=mods();r=bridge.compute_first(receipt,pin,b,s.decision_wall_ms,s.decision_mono_ns)
 need(r['operation']['decision']['lock']['native_persistence']=='PREPARED_NO_COMMIT_CLOCK','PREPARE_ONLY')
 return {'status':'COMPLETED_NATIVE_REFERENCE_PREPARE_ONLY',**s.plan(),'result':r,'result_sha256':digest(r)}
def verified_receipt(s,r):
 try:return canonical(run(s))==canonical(r)
 except (ValueError,TypeError,KeyError,OSError):return False
