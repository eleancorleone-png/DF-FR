"""Matched 160-case local synthetic scaling diagnostic."""
import json,hashlib,runpy,sys,time,resource,subprocess,os
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
import numpy as np
ROOT=Path(__file__).resolve().parent
def sha(x):return hashlib.sha256(x).hexdigest()
def enc(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def inputs():
 assert sha((ROOT/'fast.py').read_bytes())=='9fc4fa6323b68107b3f6843309183bfb8e4657f1395808e8bd2da8923e08b9d3'
 mraw=(ROOT/'manifest.json').read_bytes();assert sha(mraw)=='1fedd3cb359dce398c2fd5d18ec2ca520668c87731ff50d697ed9ce6876b3e07'
 m=json.loads(mraw);assert np.__version__=='2.3.5'
 lookup={(c['candidate'],c['seed']):c for c in m['cases']}
 return [(lookup[(c['id'],seed)]['case_id'],c['ast'],seed,lookup[(c['id'],seed)]['rows_sha']) for c in m['candidates'][:10] for seed in range(40000,40016)]
def work(cs):
 F=runpy.run_path(str(ROOT/'fast.py'));cache={}
 for cid,ast,seed,want in cs:
  if seed not in cache:
   full=F['rows'](seed,100005)
   assert sha(full.tobytes(order='C'))==want
   cache[seed]=full[:10005].copy()
 closes=np.stack([cache[seed][:,6] for cid,ast,seed,want in cs])
 opens=np.stack([cache[seed][:,3] for cid,ast,seed,want in cs])
 sig=np.concatenate([F['signals'](ast,closes[i:i+1],opens[i:i+1]) for i,(cid,ast,seed,want) in enumerate(cs)],axis=0)
 state=F['state'](len(cs));out=np.empty((len(cs),10005,14),dtype='<i8')
 for k in range(10005):out[:,k,:]=F['step'](state,closes[:,k],sig[:,k])
 result=[]
 for (cid,ast,seed,want),v in zip(cs,out):
  assert np.all(v[:5,0]==-1) and np.all(v[:5,2]==0)
  order=v[:,2]!=0;filled=v[:,6]>0;partial=filled&(v[:,9]>0);zero=order&~filled
  result.append({'case_id':cid,'ledger_sha':sha(v.tobytes(order='C')),'cash8':int(v[-1,12]),'base_lot':int(v[-1,13]),'orders':int(order.sum()),'positive_fills':int(filled.sum()),'partial_cancels':int(partial.sum()),'zero_fill':int(zero.sum()),'fee8':int(v[:,8].sum()),'valid':10000})
 return result,resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
def run(mode,path):
 s=time.perf_counter_ns();cs=inputs()
 if mode=='direct':rs=[work(cs)]
 else:
  ns=int(mode);parts=[cs[i:i+40] for i in range(0,160,40)]
  with ProcessPoolExecutor(max_workers=ns,mp_context=get_context('spawn')) as pool:rs=list(pool.map(work,parts))
 data=[j for result,rss in rs for j in result];assert [x['case_id'] for x in data]==[c[0] for c in cs] and len(data)==160
 result={'rows':1600000,'cases':data,'max_worker_rss_kib':max(x[1] for x in rs),'aggregate_concurrent_rss':'NOT_MEASURED','mode':mode}
 with Path(path).open('xb') as f:f.write(enc(result));f.flush();os.fsync(f.fileno())
 assert json.loads(Path(path).read_bytes())==result
 print(json.dumps({'mode':mode,'inner_wall_ns':time.perf_counter_ns()-s,'case_digest':sha(enc(data)),'rows':1600000,'max_worker_rss_kib':result['max_worker_rss_kib']},sort_keys=True))
if __name__=='__main__':run(sys.argv[1],sys.argv[2])
