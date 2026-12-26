import pathlib,sys,json,hashlib,random,time,resource
P=pathlib.Path(__file__).parent
raw=(P/'freeze.json').read_bytes();assert hashlib.sha256(raw).hexdigest()=='bbb07a5edad9f18694031a1c5939417ab70de7dc630cf5f1ae536d8e8e885d7b'
f=json.loads(raw);assert hashlib.sha256((P/'native_p2f.py').read_bytes()).hexdigest()==f['native_sha256']
import native_p2f as N
idx=int(sys.argv[1]);case=f['cases'][idx];n=f['minute_bars'];rng=random.Random(case['seed']);r=[];seq=[];v=10000
for i in range(n):
 o=v;v=o+rng.choice((-3,-2,-1,1,2,3));assert v>0
 t=N.START+i*60000;r.append([t,t+59999,t+60000,o,max(o,v)+1,min(o,v)-1,v,10,'0',0,'0','0'])
 seq.append(None if i<5 else (v>o if case['rule']=='sign_up' else v<o))
c={'scene':'synthetic-X06','candidate':case['rule'],'seed':case['seed'],'signals':seq,'rows_sha':N.sha(N.canon(r)),'signal_sha':N.sha(N.canon(seq))}
c['case_id']=N.sha(N.canon({k:c[k] for k in ('seed','candidate','rows_sha','signal_sha')}))
t=time.perf_counter();result=N.run_case(c,r);elapsed=time.perf_counter()-t
out={'index':idx,'case':{k:v for k,v in c.items() if k!='signals'},'status':result['status'],'output_sha':N.sha(N.canon(result)),'rows':len(result.get('rows',{}).get('rows',[])),'oracle_rows':len(result['oracle']),'metrics':result.get('metrics'),'native_sha':N.sha(N.canon(result.get('rows',{}))),'oracle_sha':N.sha(N.canon(result['oracle'])),'native_s':elapsed,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'error':result.get('error'),'real_orders':0}
if result['status']!='PASS_SCOPED':
 (P/f'failed-case-{idx}.json').write_text(json.dumps(result,sort_keys=True))
print(json.dumps(out,sort_keys=True))
sys.exit(0 if result['status']=='PASS_SCOPED' else 2)
