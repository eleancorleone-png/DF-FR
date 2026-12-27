"""Immutable fixed synthetic proxy control, shared worker, exact Fraction oracle.
No search, caller-supplied strategy or real market order. Float proxy distinct
from native actual simulated fills. Core replay does not import NumPy.
"""
from dataclasses import dataclass
import math,json
from fractions import Fraction as F
from .contract import canonical,digest,_id,_fields,ContractError
from .fast_proxy import fixture,oracle,NUMPY,SOURCE_REF

SCHEMA='df-fr/fixed-fast-proxy-spec/v0.1'
@dataclass(frozen=True)
class FastSpec:
    experiment_id:str;run_id:str;branch:str;source_sha256:str;spec_sha256:str
    @property
    def market_id(self):return 'SYNTHETIC.FAST_PROXY'
    def plan(self):return {'schema':'df-fr/fixed-fast-proxy-plan/v0.1','experiment_id':self.experiment_id,'run_id':self.run_id,'branch':self.branch,'scope':'SYNTHETIC_FAST_PROXY_CONTROL','adapter':'fixed_numpy_proxy','spec_sha256':self.spec_sha256,'source_sha256':self.source_sha256,'market_id':self.market_id,'row_count':360,'qualification':'NOT_EVALUATED','real_orders':0}

def parse_obj(o):
    _fields(o,('schema','experiment_id','run_id','branch','scope','adapter','inputs','input_sha256'),'FAST_SPEC_FIELDS')
    if o['scope']!='synthetic_fixture' or o['adapter']!='fixed_numpy_proxy' or o['branch'] not in ('A','B'):raise ContractError('FAST_SCOPE_DISABLED')
    exp=_id(o['experiment_id'],'INVALID_EXPERIMENT_ID');rid=_id(o['run_id'],'INVALID_RUN_ID');data=json.loads(canonical(fixture()))
    if canonical(o['inputs'])!=canonical(data) or o['input_sha256']!=digest(data):raise ContractError('FAST_FIXED_INPUT_MISMATCH')
    return FastSpec(exp,rid,o['branch'],o['input_sha256'],digest(o))

def freeze(experiment_id,run_id,branch):
    data=json.loads(canonical(fixture()));return canonical({'schema':SCHEMA,'experiment_id':experiment_id,'run_id':run_id,'branch':branch,'scope':'synthetic_fixture','adapter':'fixed_numpy_proxy','inputs':data,'input_sha256':digest(data)})

def wrap(spec,result):return {'status':'COMPLETED_SYNTHETIC_FAST_PROXY_CONTROL',**spec.plan(),'result':result,'result_sha256':digest(result)}

def verified_receipt(spec,receipt):
    try:
        r=receipt['result'];a=r['actual'];exact=oracle(fixture());errors=[]
        _fields(a,('cash_final','return','drawdown','virtual_proxy_order_counts'),'FAST_RESULT_FIELDS')
        for k in a:
            if type(a[k]) is not list or len(a[k])!=2:return False
        for i,row in enumerate(exact):
            for k in ('cash_final','return','drawdown'):
                v=a[k][i]
                if type(v) not in (int,float) or not math.isfinite(v):return False
                errors.append(abs(v-float(F(row[k]))))
            if type(a['virtual_proxy_order_counts'][i]) is not int or a['virtual_proxy_order_counts'][i]!=row['virtual_proxy_order_counts']:return False
        if max(errors)>1e-9:return False
        expected={'status':'PASS_SCOPED_FRESH_SYNTHETIC_FAST_PROXY','source_ref':SOURCE_REF,'numpy_version':NUMPY,'input_sha256':spec.source_sha256,'rows':360,'funding_events':3,'fee_arms':2,'actual':a,'oracle':exact,'max_absolute_numeric_error':max(errors),'scope':'SYNTHETIC_FIXED_PRICE_PROXY_ONLY','actual_fills':'NOT_APPLICABLE','qualified_strategies':0,'real_market_requests':0,'real_orders':0,'new_strategy_search':False}
        return canonical(receipt)==canonical(wrap(spec,expected))
    except (ContractError,ValueError,TypeError,ArithmeticError,IndexError,KeyError,RecursionError):return False
