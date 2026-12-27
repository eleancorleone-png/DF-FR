"""Fixed synthetic FR032 virtual control admission and no-native receipt oracle.
This is not a strategy DSL or actual market adapter. Only one immutable freshly
constructed artificial control is admitted, and original archived code verifies
actual virtual output. Data/receipt hashes are integrity checks, not authority.
"""
from dataclasses import dataclass
import json
from .contract import canonical,digest,_id,_fields,ContractError
from .virtual_control import fixture,SOURCE_SHA,SOURCE_REF,_verified_legacy,VirtualControlError

SCHEMA='df-fr/fixed-virtual-control-spec/v0.1'
@dataclass(frozen=True)
class VirtualSpec:
    experiment_id:str;run_id:str;branch:str;input_bytes:bytes;source_sha256:str;spec_sha256:str
    @property
    def market_id(self):return 'SYNTHETIC.FR032_PROXY'
    def inputs(self):return json.loads(self.input_bytes)
    def plan(self):return {'schema':'df-fr/fixed-virtual-control-plan/v0.1','experiment_id':self.experiment_id,'run_id':self.run_id,'branch':self.branch,
       'scope':'SYNTHETIC_VIRTUAL_CONTROL','adapter':'fr032_fixed_control_rc11','spec_sha256':self.spec_sha256,'source_sha256':self.source_sha256,
       'engine_code_sha256':SOURCE_SHA,'market_id':self.market_id,'row_count':120,'qualification':'NOT_EVALUATED','real_orders':0}

def parse_obj(o):
    _fields(o,('schema','experiment_id','run_id','branch','scope','adapter','inputs','input_sha256','engine_code_sha256'),'VIRTUAL_SPEC_FIELDS')
    if o['scope']!='synthetic_fixture' or o['adapter']!='fr032_fixed_control_rc11' or o['branch'] not in ('A','B') or o['engine_code_sha256']!=SOURCE_SHA:raise ContractError('VIRTUAL_SCOPE_DISABLED')
    exp=_id(o['experiment_id'],'INVALID_EXPERIMENT_ID');r=_id(o['run_id'],'INVALID_RUN_ID')
    case,rows=fixture();expected={'case':case,'rows':rows}
    if canonical(o['inputs'])!=canonical(expected) or o['input_sha256']!=digest(expected):raise ContractError('VIRTUAL_CONTROL_INPUT_MISMATCH')
    return VirtualSpec(exp,r,o['branch'],canonical(expected),o['input_sha256'],digest(o))

def freeze(experiment_id,run_id,branch):
    case,rows=fixture();inputs={'case':case,'rows':rows}
    return canonical({'schema':SCHEMA,'experiment_id':experiment_id,'run_id':run_id,'branch':branch,'scope':'synthetic_fixture','adapter':'fr032_fixed_control_rc11','inputs':inputs,'input_sha256':digest(inputs),'engine_code_sha256':SOURCE_SHA})

def wrap(spec,result):
    return {'status':'COMPLETED_SYNTHETIC_VIRTUAL_CONTROL',**spec.plan(), 'result':result,'result_sha256':digest(result)}

def verified_receipt(spec,receipt):
    """Rebuild exact independent integer oracle and check stored native ledger.
    Does not call Nautilus or execute the adapter; old verifier is exact pinned source.
    Cannot prove authenticity against an adversary who controls the whole DB.
    """
    try:
        body=spec.inputs();case,source_rows=body['case'],body['rows'];seq=case['signals']
        result=receipt['result'];actual=result['rows'];legacy=_verified_legacy()
        _fields(actual,('rows','orders','fills','cancels','errors','events','cash','base','open_orders','reveals'),'VIRTUAL_ACTUAL_FIELDS')
        oracle=legacy.expected(100000,2,'proportional',source_rows,seq)
        # Original in-memory native events and reveals were tuples; persisted JSON arrays are normalized back only for verification.
        observed={**actual,'events':[tuple(x) for x in actual['events']],'reveals':[tuple(x) for x in actual['reveals']]}
        metrics=legacy.verify(observed,oracle,source_rows,seq)
        if not (metrics['fill_count']>0 and metrics['partial_count']>0 and metrics['zero_fill_cancels']>0):return False
        expected={'status':'PASS_SCOPED','case_id':case['case_id'],'scene':case['scene'],'candidate':case['candidate'],'signal_sha':case['signal_sha'],'rows_sha':case['rows_sha'],
                  'capital':100000,'depth':2,'rule':'proportional','rows':actual,'oracle':oracle,'metrics':metrics,'case_hash':case['case_id']}
        return canonical(receipt)==canonical(wrap(spec,expected))
    except (VirtualControlError,ContractError,ValueError,TypeError,IndexError,KeyError,ArithmeticError,RecursionError):return False
