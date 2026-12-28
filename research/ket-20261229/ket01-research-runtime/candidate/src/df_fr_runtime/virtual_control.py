"""Fixed new synthetic execution control using the exact archived FR032 engine.
No arbitrary strategy DSL, no external endpoints, no real market data or funds.
This tiny control is NOT an economically meaningful strategy or search task.
"""
from hashlib import sha256
from importlib.metadata import version,PackageNotFoundError
from pathlib import Path
from .contract import digest

SOURCE_SHA='c338bef0edba1f0881dca99188b373892e0bbf011765d19ba08a005ade88da61'
SOURCE_REF='research/financial-lab/DF-FR-032-source.json@09da21a01417e8384320dfe7d28e7e1cb7d1242c'
class VirtualControlError(ValueError):pass

def fixture():
    # Fixed arbitrary prices/signals exercise only existing engine transitions.
    # No real observations, optimization, strategy search or OOS selection.
    start=1735862400000;rows=[];signals=[]
    planted={5:True,6:False,7:True,8:False,9:True,10:False,11:True,12:False,13:True,14:False,20:True,21:False}
    for i in range(120):
        c=2500 if i<9 else 3000 if i<13 else 6000 if i<20 else 10000
        t=start+i*60000
        rows.append([t,t+59999,t+60000,str(c),str(c+1),str(c-1),str(c),'10','0',0,'0','0'])
        signals.append(None if i<5 else planted.get(i,False))
    case={'scene':'W2_4_FRESH_SYNTHETIC_CONTROL','candidate':'CONTROL_ONLY_NO_STRATEGY_SEARCH','ast_sha':digest({'control':'predefined virtual engine test only'}),'rows_sha':digest(rows),'signal_sha':digest(signals),'signals':signals}
    case['case_id']=digest({k:case[k] for k in ('scene','candidate','ast_sha','rows_sha','signal_sha')})
    return case,rows

def _verified_legacy():
    source=Path(__file__).resolve().parent/'legacy'/'fr032_native.py'
    if sha256(source.read_bytes()).hexdigest()!=SOURCE_SHA:raise VirtualControlError('LEGACY_SOURCE_PIN_MISMATCH')
    from .legacy import fr032_native
    return fr032_native

def execute_case(case,rows):
    try:engine=version('nautilus-trader')
    except PackageNotFoundError as exc:raise VirtualControlError('NATIVE_DEPENDENCY_NOT_INSTALLED') from exc
    if engine!='2.0.0rc11':raise VirtualControlError('NATIVE_VERSION_MISMATCH')
    fr032_native=_verified_legacy()
    actual=fr032_native.run_case(case,rows)
    if actual.get('status')!='PASS_SCOPED':raise VirtualControlError('NATIVE_CONTROL_ORACLE_HOLD')
    metrics=actual['metrics'];native_rows=actual['rows'];oracle=actual['oracle']
    if len(oracle)!=120 or native_rows['errors'] or native_rows['open_orders']!=0:raise VirtualControlError('NATIVE_CONTROL_COVERAGE')
    if not (metrics['fill_count']>0 and metrics['partial_count']>0 and metrics['zero_fill_cancels']>0):raise VirtualControlError('CONTROL_NO_POSITIVE_PARTIAL_ZERO')
    return actual,engine

def run():
    case,rows=fixture();actual,engine=execute_case(case,rows);metrics=actual['metrics'];native_rows=actual['rows'];oracle=actual['oracle']
    return {'status':'PASS_SCOPED_FRESH_SYNTHETIC_NATIVE_VIRTUAL_CONTROL','scope':'SYNTHETIC_FIXTURE_ONLY',
            'source_ref':SOURCE_REF,'source_sha256':SOURCE_SHA,'native_version':engine,'case_id':case['case_id'],
            'input_rows_sha256':case['rows_sha'],'predefined_control_signal_sha256':case['signal_sha'],
            'native_result_sha256':digest(actual),'native_ledger_sha256':digest(native_rows),'oracle_sha256':digest(oracle),
            'bars':len(rows),'independent_oracle_rows':len(oracle),'metrics':metrics,
            'virtual_cash':native_rows['cash'],'virtual_base':native_rows['base'],'simulated_open_orders':0,
            'real_orders':0,'real_market_requests':0,'strategy_qualified':False,'new_strategy_search':False}
