"""P2-A fixed fresh native-only arm; exactly five source-pinned synthetic cases."""
import hashlib,json,sys,pathlib,time
ROOT=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
def sha(x):return hashlib.sha256(x).hexdigest()
def need(x,m):
 if not x:raise ValueError(m)
def raw(name,pin):
 b=(ROOT/name).read_bytes();need(sha(b)==pin,'PIN_'+name);return b
ids=['055ee08e76c0c7cabca961b58f1da292825840e93afa83035de452f4ccb5c712','02c513c0a5de8bd98ad93f025234ff377b00f38f8348d3791038405beb4c71e2','0c3617a651185cab789a8b98f7be59e61564284ae59d74251770bc11f4adfdb0','06fe1589f792766e258da8a8f507d1a68981655a7d8ec0aaa1f014ce50d24714','ab1f8700ee2668e5cef4f3e6ba91bb763cf2b735eeb6dd36bd5d39e2a9b242c2']
m=json.loads(raw('manifest.json','75248976aa2033313fb90c036683a36835464eb6c70f74b1e39e88fbdbb56501'))
h=json.loads(raw('historical.json','e802c9048e6bf0278ab81420dbbb9226ce04f6edce4a25b17af0df0567c7f33a'))
raw('native.py','c338bef0edba1f0881dca99188b373892e0bbf011765d19ba08a005ade88da61')
import native as n
need(m['synthetic_only'] is True and h['actual_market_data'] is False and h['real_orders']==0,'SCOPE')
cases={x['case_id']:x for x in m['cases']};need(len(cases)==124,'CASE_COUNT')
old={}
for arm in ('parallel_pair','serial_pair','remaining'):
 for x in h[arm]['cases']:
  k=x['case_id'];r=x['result'];need(k not in old or old[k]==r,'HISTORICAL_DUPLICATE_CONFLICT');old[k]=r
actual=[];summary=[]
for k in ids:
 c=cases[k];rows=m['scenes'][c['scene']]['rows']
 need(len(rows)==len(c['signals'])==120 and n.sha(n.canon(rows))==c['rows_sha'] and n.sha(n.canon(c['signals']))==c['signal_sha'] and n.sha(n.canon(c['ast']))==c['ast_sha'] and k==n.sha(n.canon({f:c[f] for f in ('scene','candidate','ast_sha','rows_sha','signal_sha')})),'CASE_BIND')
 s=time.perf_counter_ns();r=n.run_case(c,rows);elapsed=time.perf_counter_ns()-s
 r=json.loads(json.dumps(r,sort_keys=True,allow_nan=False))
 actual.append({'case_id':k,'fresh_result':r,'elapsed_ns':elapsed})
 ref=old[k]
 diffs=[f for f in sorted(set(ref)|set(r)) if ref.get(f)!=r.get(f)]
 summary.append({'case_id':k,'scene':c['scene'],'status':r.get('status'),'full_exact':not diffs,'differing_keys':diffs,'metrics_equal':r.get('metrics')==ref.get('metrics'),'oracle_equal':r.get('oracle')==ref.get('oracle'),'native_rows_equal':r.get('rows')==ref.get('rows'),'historical_result_sha256':n.sha(n.canon(ref)),'fresh_result_sha256':n.sha(n.canon(r)),'metrics':r.get('metrics')})
 # preserve all actual evidence even on a later exception
 (ROOT/'actual.json').write_text(json.dumps(actual,sort_keys=True,allow_nan=False))
 (ROOT/'summary.json').write_text(json.dumps(summary,sort_keys=True,allow_nan=False))
print(json.dumps({'results':summary,'real_orders':0,'real_market_requests':0,'formal_acceptance':'HOLD'},sort_keys=True))
