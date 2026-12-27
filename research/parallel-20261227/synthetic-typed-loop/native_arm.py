"""Separate actual fixed FR032 native arm; reads the already committed preparation only."""
from pathlib import Path
import argparse,json,hashlib,runpy,time,resource
from importlib.metadata import version
ROOT=Path(__file__).resolve().parent
PIN='c338bef0edba1f0881dca99188b373892e0bbf011765d19ba08a005ade88da61'
REASONS=('WARMUP','HOLD_POSITION','FLAT','ZERO_SIZE','MIN_NOTIONAL','CASH_BUDGET','INVENTORY','OK')
def enc(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(x):return sha(enc(x))
def need(x,s):
    if not x:raise ValueError(s)
def main():
    p=argparse.ArgumentParser();p.add_argument('prepared',type=Path);p.add_argument('prepared_sha');p.add_argument('output',type=Path);a=p.parse_args()
    need(not a.output.exists(),'NO_OVERWRITE')
    b=a.prepared.read_bytes();need(sha(b)==a.prepared_sha,'FIXED_PREPARATION_PIN');d=json.loads(b)
    need(d['status']=='SCOPED_SYNTHETIC_FAST_PREPARATION_NOT_NATIVE' and d['real_orders']==0 and d['real_market_data'] is False and
         len(d['native_cases'])<=6 and len(d['nominee_ids'])<=2,'FIXED_NATIVE_SCOPE')
    src=ROOT/'source/fr032_native.py';need(sha(src.read_bytes())==PIN and version('nautilus-trader')=='2.0.0rc11','NATIVE_SOURCE_VERSION')
    N=runpy.run_path(str(src));results=[];t=time.monotonic()
    for x in d['native_cases']:
        c=x['case'];rows=x['rows'];s=c['signals'];f=x['fast_ledger']
        need(c['candidate'] in d['nominee_ids'] and len(rows)==len(s)==120 and s[:5]==[None]*5 and all(type(v) is bool for v in s[5:]),'FIXED_NATIVE_BINDING')
        need(digest(rows)==c['rows_sha'] and digest(s)==c['signal_sha'] and digest({k:c[k] for k in ('scene','candidate','rows_sha','signal_sha')})==c['case_id'] and
             (f is None or len(f)==120 and digest(f)==x['fast_ledger_sha256']),'NATIVE_CASE_HASH')
        try:
            r=N['run_case'](c,rows);diff=[]
            if r['status']=='PASS_SCOPED' and f is not None:
                need(len(r['oracle'])==120,'NATIVE_ORACLE_ROWS')
                for i,(fast,o) in enumerate(zip(f,r['oracle'])):
                    y=[{'WARMUP':-1,'FLAT':0,'LONG':1}[o['signal']],REASONS.index(o['reason']),{'NONE':0,'BUY':1,'SELL':-1}[o['action']],o['cash_before8'],o['base_before_lot'],o['requested_lot'],o['filled_lot'],o['price_cents'],o['fee8'],o['remaining_lot'],o.get('consumed_before_lot',0),o.get('available_lot',0),o['cash_after8'],o['base_after_lot']]
                    if y!=fast:diff.append({'row':i,'fast':fast,'native_oracle':y})
                status='PASS_MATCHED_14_INTEGER_FIELDS' if not diff else 'HOLD_DIFFERENTIAL'
            else:status='HOLD_NATIVE_OR_FAST'
            results.append({'case_id':c['case_id'],'scene':c['scene'],'candidate':c['candidate'],'status':status,
                            'actual_native':r,'mismatch_rows':diff,'compared_rows':120 if r['status']=='PASS_SCOPED' and f is not None else 0})
        except Exception as e:results.append({'case_id':c['case_id'],'scene':c['scene'],'candidate':c['candidate'],'status':'HOLD_NATIVE_EXCEPTION','reason':type(e).__name__+':'+str(e)[:200],'compared_rows':0})
    need(sha(a.prepared.read_bytes())==a.prepared_sha,'PREPARATION_CHANGED')
    allpass=bool(results) and all(x['status']=='PASS_MATCHED_14_INTEGER_FIELDS' for x in results)
    x={'status':'PASS_SCOPED_ACTUAL_MATCHED_SYNTHETIC_NATIVE' if allpass else 'HOLD_NATIVE_OR_EMPTY','source_sha256':PIN,'native_version':version('nautilus-trader'),
       'prepared_sha256':a.prepared_sha,'actual_cases':results,'actual_case_count':len(results),'compared_integer_fields':14*sum(i['compared_rows'] for i in results),
       'resource':{'elapsed_seconds':time.monotonic()-t,'peak_RSS_KiB':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},
       'real_orders':0,'real_market_data':False,'esa_granted':False,'no_frozen_oos_read':True}
    with a.output.open('xb') as f:f.write(enc(x)+b'\n')
    print(json.dumps({'status':x['status'],'case_count':len(results),'sha256':sha(a.output.read_bytes())},sort_keys=True))
    return 0 if allpass else 2
if __name__=='__main__':raise SystemExit(main())
