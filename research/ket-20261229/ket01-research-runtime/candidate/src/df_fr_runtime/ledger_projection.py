"""Read-only scoped synthetic virtual ledger drill-down.
Uses the actual committed FR032 ledger and exact validated receipt, not a new
simulator or a replacement for existing Stage A v6 ledger projection. No data
from live accounts/market or actual financial eligibility.
"""
from datetime import datetime,timezone
from collections import Counter
from .task_store import _open,_load
from .virtual_contract import VirtualSpec
from .contract import digest

class LedgerProjectionError(ValueError):pass

def detail(path,key,offset=0,limit=20):
    if type(offset) is not int or offset<0 or type(limit) is not int or not 1<=limit<=100:raise LedgerProjectionError('INVALID_PAGE')
    with _open(path,'ro') as db:
        db.execute('BEGIN');spec,state,receipt=_load(db,key)
        if not isinstance(spec,VirtualSpec):raise LedgerProjectionError('NOT_VIRTUAL_CONTROL')
        if state!='COMPLETED' or receipt is None:raise LedgerProjectionError('VIRTUAL_CONTROL_NOT_COMPLETED')
        result=receipt['result'];actual=result['rows'];oracle=result['oracle'];metrics=result['metrics']
        orders=actual['orders'];fills={}
        for f in actual['fills']:fills.setdefault(f['id'],[]).append(f)
        # Display explicit fields from validated result, not arbitrary nested legacy records.
        displayed=[]
        for o in orders[offset:offset+limit]:
            displayed.append({**{k:o[k] for k in ('id','t','status','filled','leaves','requested','limit_price','side')},
                'fills':[{k:f[k] for k in ('id','side','qty','price','commission','ns','liquidity')} for f in fills.get(o['id'],[])],
                'simulation_classification':'SYNTHETIC_VIRTUAL_CONTROL'})
        # Exact integer oracle/actual fields; strings are preserved for monetary display.
        last=oracle[-1];reasons=Counter(r['reason'] for r in oracle)
        balances={'virtual_cash_quote':actual['cash'],'virtual_base':actual['base'],
                  'cash_after_1e8':last['cash_after8'],'base_after_milli_lots':last['base_after_lot'],
                  'initial_virtual_quote':result['capital'],'end_equity_synthetic_mark':metrics['end_equity_at_synthetic_mark'],
                  'fee_quote':metrics['fee_quote'],'spread_cost_quote':metrics['spread_cost_quote']}
        return {'schema':'df-fr/virtual-control-ledger-detail/v0.1','scope':'SYNTHETIC_VIRTUAL_CONTROL','task_key':key,'receipt_sha256':digest(receipt),
           'result_sha256':receipt['result_sha256'],'read_at':datetime.now(timezone.utc).isoformat().replace('+00:00','Z'),
           'source':'LOCAL_SQLITE_VERIFIED_RECEIPT','source_code_sha256':spec.plan()['engine_code_sha256'],
           'simulation_status':'COMPLETED','qualification':'NOT_EVALUATED','real_orders':0,'actual_market_fills':'NOT_APPLICABLE',
           'account':balances,'order_counts':{k:metrics[k] for k in ('submitted_orders','fill_count','partial_count','zero_fill_cancels','all_cancels')},
           'open_virtual_orders':actual['open_orders'],'oracle_rows':len(oracle),'decision_reasons':dict(reasons),
           'orders':displayed,'page_offset':offset,'page_limit':limit,'next_offset':offset+limit if offset+limit<len(orders) else None}
