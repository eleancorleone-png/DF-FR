import json,pathlib
p=pathlib.Path('.');r=json.loads((p/'result.json').read_bytes());f=json.loads((p/'freeze.json').read_bytes());assert r['status']=='PASS_SCOPED' and [x['workers'] for x in r['arms']]==f['workers']
base=None;out=[]
for arm in r['arms']:
 cases=arm['cases'];assert len(cases)==4 and [x['index'] for x in cases]==list(range(4))
 sig=[(x['case']['case_id'],x['case']['rows_sha'],x['case']['signal_sha'],x['output_sha'],x['native_sha'],x['oracle_sha'],x['metrics']) for x in cases]
 assert all(x['rows']==x['oracle_rows']==10000 and x['exit_code']==0 and x['status']=='PASS_SCOPED' and x['real_orders']==0 for x in cases)
 if base is None:base=sig
 else:assert sig==base
 out.append({'workers':arm['workers'],'wall_s':arm['wall_s'],'speedup_vs_1':r['arms'][0]['wall_s']/arm['wall_s'],'orders':sum(x['metrics']['submitted_orders'] for x in cases),'fills':sum(x['metrics']['fill_count'] for x in cases),'individual_peak_rss_kib':[x['peak_rss_kib'] for x in cases]})
assert sig[0][1]==sig[1][1] and sig[2][1]==sig[3][1] and sig[0][1]!=sig[2][1]
assert len({x[2] for x in sig})==4
print(json.dumps({'status':'PASS_SCOPED_READ_ONLY_DIFF','arms':out,'native_virtual_decisions':120000,'repetitions':1,'aggregate_rss':'NOT_MEASURED','real_orders':0},sort_keys=True))
