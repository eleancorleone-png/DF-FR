import hashlib,json,pathlib
p=pathlib.Path('.'); results=[]
for n in (10000,50000):
 h=hashlib.sha256()
 for i in range(n):
  t=1735689600000000000+(i+1)*60000000000
  h.update(f'B:{t}:{1000+i%100}\nD:{t+1000000}:{1000+i%100}\n'.encode())
 a,b=[json.loads((p/f'{m}-{n}.json').read_bytes()) for m in ('whole','stream')]
 for r in a,b:assert r['sha256']==h.hexdigest() and r['events']==2*n and r['orders']==0 and r['cash']==5000 and r['base']==0
 assert len(b['rss_samples'])==n//500 and b['rss_samples'][-1][0]==n
 results.append({'n':n,'independent_event_sha256':h.hexdigest(),'whole_peak_kib':a['peak_rss_kib'],'stream_peak_kib':b['peak_rss_kib'],'peak_reduction_fraction':1-b['peak_rss_kib']/a['peak_rss_kib'],'stream_rss_start_kib':b['rss_samples'][0][1],'stream_rss_end_kib':b['rss_samples'][-1][1],'stream_rss_max_kib':max(x[1] for x in b['rss_samples'])})
print(json.dumps({'status':'PASS_SCOPED','results':results,'statistical_replicates':1,'claim':'independent callback fingerprint and observed peak reduction only'},sort_keys=True))
