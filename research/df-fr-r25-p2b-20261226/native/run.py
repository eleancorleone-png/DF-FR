"""P2-B independent native arm: fixed panel only, no fast ledger input."""
import hashlib,json,sys,pathlib,time
ROOT=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
def sha(b):return hashlib.sha256(b).hexdigest()
def need(x,m):
 if not x:raise ValueError(m)
def pin(name,h):
 r=(ROOT/name).read_bytes();need(sha(r)==h,'PIN_'+name);return r
p=json.loads(pin('panel.json','9841f1557144bf194761cc4d2a4b1fc4b53029c623cf781ff938ae0b5ae6d85f'))
pin('native.py','c338bef0edba1f0881dca99188b373892e0bbf011765d19ba08a005ade88da61')
import native as n
ids=['04ec59254076f56f4f519238a82768fc213afcb8e14a112dd0a36cea7213aca0','3a4e47d9bcbcf5b855343d4bfc4659dda8ccf1be48c937be070f46f55e2f56aa']
asts=[['term','b',True],['gt',['term','n','delta5'],['term','n','0']]]
need(len(p['cases'])==8,'COUNT')
actual=[];summary=[]
for i,c in enumerate(p['cases']):
 seed=40100+i//2;rows=c['rows'];signals=c['signals'];need(c['seed']==seed and c['candidate']==ids[i%2] and c['ast']==asts[i%2],'FROZEN_SELECTION')
 need(len(rows)==len(signals)==120 and signals[:5]==[None]*5 and all(type(v)is int and v in (0,1) for v in signals[5:]),'SIGNAL_ENCODING')
 need(n.sha(n.canon(rows))==c['rows_sha'] and n.sha(n.canon(signals))==c['signal_sha'] and n.sha(n.canon({k:c[k] for k in ('seed','rows_sha','candidate','signal_sha')}))==c['case_id'],'SOURCE_BINDING')
 need(all(r[:3]==[n.START+j*60000,n.START+(j+1)*60000-1,n.START+(j+1)*60000] for j,r in enumerate(rows)),'TIME')
 # Lossless bridge: FR032 validates bool identity; panel encodes the same boolean domain using 0/1.
 seq=[None if v is None else bool(v) for v in signals]
 need([None if v is None else int(v) for v in seq]==signals,'SIGNAL_ROUNDTRIP')
 case={**c,'signals':seq}
 s=time.perf_counter_ns()
 try:r=n.run_case(case,rows)
 except Exception as e:r={'status':'HOLD','case_id':c['case_id'],'error':type(e).__name__+':'+str(e)[:220]}
 r=json.loads(json.dumps(r,sort_keys=True,allow_nan=False))
 elapsed=time.perf_counter_ns()-s
 actual.append({'case_id':c['case_id'],'fresh_result':r,'elapsed_ns':elapsed})
 summary.append({'case_id':c['case_id'],'seed':seed,'candidate':c['candidate'],'status':r.get('status'),'result_sha256':n.sha(n.canon(r)),'oracle_sha256':n.sha(n.canon(r['oracle'])) if 'oracle'in r else None,'metrics':r.get('metrics'),'error':r.get('error'),'rows':len(r.get('oracle',[]))})
 (ROOT/'actual.json').write_text(json.dumps(actual,sort_keys=True,allow_nan=False))
 (ROOT/'summary.json').write_text(json.dumps(summary,sort_keys=True,allow_nan=False))
print(json.dumps({'arm':'native_only','status':'PASS_SCOPED' if all(x['status']=='PASS_SCOPED' for x in summary) else 'HOLD','results':summary,'signal_conversion':'None unchanged; exact integer 0/1 -> bool False/True; lossless roundtrip; source rows untouched','real_market_requests':0,'real_orders':0,'formal_acceptance':'HOLD'},sort_keys=True))
