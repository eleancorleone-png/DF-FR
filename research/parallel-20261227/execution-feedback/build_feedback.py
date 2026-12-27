"""Read-only feedback projection from fixed, previously executed synthetic P2-B pair.
No strategy execution, simulator imports, raw market data, or candidate promotion.
"""
import hashlib,json
from decimal import Decimal
from pathlib import Path
PINS={'panel.json':'9841f1557144bf194761cc4d2a4b1fc4b53029c623cf781ff938ae0b5ae6d85f','fast-ledger.json':'d7817694b8275942411a3fd1fcfeccc801cf6014329a46ee4796bc7bfd5ef0a5','paired-receipt.json':'1a640bde415cce978b84f6f83c481c901937b977df73692431dc8d02f0a01d91','native/summary.json':'59d56bafadd8df02d398d1185748c063aa68f20987b75f579abc299567814028'}
def need(ok,why):
    if not ok:raise ValueError(why)
def load(root):
    data={}
    for f,h in PINS.items():
        b=(root/f).read_bytes();need(hashlib.sha256(b).hexdigest()==h,'SOURCE_PIN');data[f]=json.loads(b)
    return data
def run(root):
    d=load(root);p=d['panel.json']['cases'];f=d['fast-ledger.json']['cases'];n=d['native/summary.json'];r=d['paired-receipt.json']
    need(len(p)==len(f)==len(n)==8 and r['mismatch_count']==0 and r['compared_integer_fields']==13440 and r['real_data'] is False,'SCOPE')
    rows=[]; totals={k:0 for k in ('submitted_orders','fill_count','partial_count','all_cancels','zero_fill_cancels')}
    for a,b,c in zip(p,f,n):
        need(a['case_id']==b['case_id']==c['case_id'] and a['candidate']==c['candidate'] and a['seed']==c['seed'] and c['status']=='PASS_SCOPED','CASE_BINDING')
        ledger=b['ledger'];need(len(ledger)==120 and len(a['rows'])==120 and all(len(x)==14 for x in ledger),'ROW_SCOPE')
        need(ledger[0][3]==10000000000000 and ledger[0][4]==0,'INITIAL')
        need(all(x[12]==y[3] and x[13]==y[4] for x,y in zip(ledger,ledger[1:])),'ADJACENCY')
        req=sum(x[5] for x in ledger);fill=sum(x[6] for x in ledger)
        cnt={'submitted_orders':sum(x[2]!=0 for x in ledger),'fill_count':sum(x[6]>0 for x in ledger),'partial_count':sum(0<x[6]<x[5] for x in ledger),'zero_fill_cancels':sum(x[2]!=0 and x[6]==0 for x in ledger),'all_cancels':sum(x[2]!=0 and x[6]<x[5] for x in ledger)}
        for k,v in cnt.items():need(v==c['metrics'][k],k);totals[k]+=v
        fee=Decimal(sum(x[8] for x in ledger))/Decimal(10**8)
        need(fee==Decimal(c['metrics']['fee_quote']),'FEE')
        cash=Decimal(ledger[-1][12])/Decimal(10**8);base=Decimal(ledger[-1][13])/Decimal(1000)
        terminal=cash+base*Decimal(a['rows'][-1][6]);need(terminal==Decimal(c['metrics']['end_equity_at_synthetic_mark']),'TERMINAL')
        delta=terminal-Decimal(100000)
        rows.append({'case_id':a['case_id'],'candidate_id':a['candidate'],'seed':a['seed'],'source_rows_sha':a['rows_sha'],'signal_sha':a['signal_sha'],'native_result_sha256':c['result_sha256'],'ledger_rows':120,'paired_semantics':'PASS_SCOPED_ORIGINAL_EQUIVALENCE','execution_counts':cnt,'requested_lots':req,'filled_lots':fill,'unfilled_lots':req-fill,'fee_quote':str(fee),'ending_cash_quote':str(cash),'ending_base':str(base),'end_marked_equity_quote':str(terminal),'delta_vs_initial_quote':str(delta),'outcome_class':'NO_ORDERS' if cnt['submitted_orders']==0 else 'NEGATIVE_TERMINAL_DELTA' if delta<0 else 'POSITIVE_TERMINAL_DELTA' if delta>0 else 'ZERO_TERMINAL_DELTA','proxy_score':None,'precise_independent_score':None,'selection_probability':None,'rejection_reason':None,'label_maturity_time':None,'scientific_or_financial_qualification':'NOT_EVALUATED'})
    need(totals==r['synthetic_metrics'],'COUNTS')
    by_seed={str(s):[x['case_id'] for x in rows if x['seed']==s] for s in sorted({x['seed'] for x in rows})}
    need(len(by_seed)==4 and all(len(v)==2 for v in by_seed.values()),'SEED_PAIR')
    return {'status':'SCOPED_READ_ONLY_EXECUTION_FEEDBACK','input_pins':PINS,'feedback_records':rows,'coverage':{'previously_selected_cases':8,'paired_completed_cases':8,'unselected_cases':None,'independent_rank_quality':'NOT_MEASURED','proxy_selection_bias':'NOT_IDENTIFIED'},'paired_case_ids_by_seed':by_seed,'execution_counts':totals,'rows':960,'new_scientific_runs':0,'real_market_data':False,'real_orders':0,'esa_granted':False,'qualification':'NOT_EVALUATED','limits':['original fast/native same calculation semantics, not independent cheap versus precise utility scoring','no selection probability or unselected evidence, no attribution of proxy bias','synthetic marks and initial capital, no market returns or candidate promotion','no new experiment; only sum and terminal arithmetic of archived rows']}
if __name__=='__main__':
    print(json.dumps(run(Path(__file__).parent/'input'),sort_keys=True,indent=2,allow_nan=False))
