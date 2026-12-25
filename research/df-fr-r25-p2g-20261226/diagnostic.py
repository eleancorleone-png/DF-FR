"""Offline synthetic sensitivity only. No engine, exchange or account interaction."""
import argparse, hashlib, json
from collections import Counter
from pathlib import Path
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(o):return json.dumps(o,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def required(ok,reason):
 if not ok:raise ValueError(reason)
def recalc(rows,signals,limit=2000,fresh=False):
 cash=100000*10**8; base=0; spent_by_level={}; output=[]
 for bar,flag in zip(rows,signals):
  c=int(bar[6]); side='LONG' if flag is True else 'FLAT' if flag is False else 'WARMUP'
  entry=dict(t=bar[2],signal=side,cash_before8=cash,base_before_lot=base,action='NONE',requested_lot=0,filled_lot=0,price_cents=0,fee8=0,remaining_lot=0)
  reason='WARMUP' if flag is None else 'HOLD_POSITION' if flag and base else 'FLAT' if not flag and not base else None
  if reason is None:
   buy=flag is True
   price=c*100+(5 if buy else -5)
   amount=(cash+base*c*100000)//(c*1000000) if buy else base
   if amount<=0:reason='ZERO_SIZE'
   elif amount*price*1000<10**9:reason='MIN_NOTIONAL'
   elif buy and amount*price*1001>cash:reason='CASH_BUDGET'
   elif not buy and amount>base:reason='INVENTORY'
   else:
    key=('ASK' if buy else 'BID',price)
    already=0 if fresh else spent_by_level.get(key,0)
    free=limit-already;required(0<=free<=limit,'DEPTH')
    filled=min(amount,free)
    if not fresh:spent_by_level[key]=already+filled
    fee=filled*price; gross=filled*price*1000
    cash=cash-gross-fee if buy else cash+gross-fee
    base=base+filled if buy else base-filled
    reason='OK'
    entry.update(action='BUY' if buy else 'SELL',requested_lot=amount,filled_lot=filled,price_cents=price,fee8=fee,remaining_lot=amount-filled,consumed_before_lot=already,available_lot=free)
  required(cash>=0 and base>=0,'ACCOUNT_BALANCE')
  entry.update(reason=reason,cash_after8=cash,base_after_lot=base)
  output.append(entry)
 return output
def stats(rows,source):
 orders=[(i,r) for i,r in enumerate(rows) if r['action']!='NONE']
 positives=[(i,r) for i,r in orders if r['filled_lot']>0]
 zeros=[(i,r) for i,r in orders if not r['filled_lot']]
 windows=[]
 for off in range(0,len(rows),10000):
  sample=rows[off:off+10000]; count=Counter('FILLED' if r['filled_lot']>0 else 'ZERO' if r['action']!='NONE' else 'NO_ORDER' for r in sample)
  windows.append({'start_index':off,'rows':len(sample),'positive':count['FILLED'],'zero':count['ZERO'],'no_order':count['NO_ORDER']})
 keys={(r['action'],r['price_cents']) for _,r in orders}
 fullkeys={(r['action'],r['price_cents']) for _,r in zeros if r['available_lot']==0}
 return {'orders':len(orders),'positive':len(positives),'zero':len(zeros),'zero_with_exhausted_depth':sum(r['available_lot']==0 for _,r in zeros),'partial':sum(0<r['filled_lot']<r['requested_lot'] for _,r in orders),'last_fill_index':positives[-1][0] if positives else None,'unique_submitted_side_price':len(keys),'unique_exhausted_side_price':len(fullkeys),'total_fee8':sum(r['fee8'] for r in rows),'final_cash8':rows[-1]['cash_after8'],'final_base_lot':rows[-1]['base_after_lot'],'final_equity8_at_synthetic_mark':rows[-1]['cash_after8']+rows[-1]['base_after_lot']*int(source[-1][6])*100000,'windows':windows,'ledger_sha256':sha(canon(rows))}
def main():
 ap=argparse.ArgumentParser();ap.add_argument('actual',type=Path);ap.add_argument('panel',type=Path);a=ap.parse_args()
 raw=a.actual.read_bytes();panel=a.panel.read_bytes()
 required(sha(raw)=='0c209b0a343d8f59df6ff13cda680e74d482a160e828d6ca9d2b4ba75ff84fdb','ACTUAL_PIN')
 required(sha(panel)=='a40ec956dff67a7280c176b0e392d522305d55e89b6a14e1eb543065647961bf','PANEL_PIN')
 act=json.loads(raw);q=next(x for x in json.loads(panel) if x['n']==100000)
 required(act['case_id']==q['case']['case_id'] and act['rows_sha']==q['case']['rows_sha'] and act['signal_sha']==q['case']['signal_sha'] and len(q['rows'])==len(q['case']['signals'])==100000 and act['depth']==2 and act['capital']==100000 and act['rule']=='proportional','FIXTURE_BINDING')
 old=recalc(q['rows'],q['case']['signals'])
 required(old==act['oracle'],'BASELINE_FULL_ROW_PARITY')
 s=stats(old,q['rows'])
 required(s['positive']==act['metrics']['fill_count'] and s['orders']==act['metrics']['submitted_orders'] and s['zero']==act['metrics']['zero_fill_cancels'],'COUNTS')
 required(s['zero']==s['zero_with_exhausted_depth'],'ZERO_FILL_DEPLETION')
 new=recalc(q['rows'],q['case']['signals'],fresh=True);new_s=stats(new,q['rows'])
 required(all(r['available_lot']==2000 and r['consumed_before_lot']==0 for r in new if r['action']!='NONE'),'FRESH_RECURRENCE')
 print(json.dumps({'status':'PASS_SCOPED_DIAGNOSTIC','baseline_full_row_parity':True,'native_evidence':'P2-F actual fixed synthetic','baseline':s,'fresh_snapshot_optimistic_counterfactual':new_s,'actual_pin':sha(raw),'panel_pin':sha(panel),'real_data':False,'real_orders':0,'counterfactual_native':'NOT_RUN','realistic_refill':'NOT_ESTABLISHED','formal_acceptance':'HOLD'},sort_keys=True,separators=(',',':')))
if __name__=='__main__':main()
