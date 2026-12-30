import sys, json, hashlib
sys.path.insert(0,'/home/northstarlab/df-fr-market-scale-combined-spot-r1-20261230-private')
import combined as c
p,t,s,j,b,m=c.modules()
ex=c.prior_exclusion(p)
ck=[c.FROZEN<=ex, len(ex)>=11]
for rel in ('df-fr-usdm-expansion-r2-20261229-private/lane-003/binding.private.json','df-fr-daily-prototype-public-warmup-20261229-private/binding.private.json'):
 o=c.private(c.H/rel);ck.append(o.get('identity',o)['base_asset'] in ex)
ck.append(not c.urllib.request.getproxies())
ck.append(not any((c.R/x).exists() for x in ('directory-authorized.json','directory-attempt.json','run-authorized.json','run-attempt.json')))
ck.append(len(p.C.candidates())==12)
ck.append(c.sha(c.SN.parent/'universe.py')==m.PINS['universe.py'])
ck.append(p.websocket.__version__=='1.9.2')
print(json.dumps({'conditions':ck,'scope':'LOCAL_PREFLIGHT_ONLY','all':all(ck),'pins':len(c.PIN),'max_bytes':m.MAX_BYTES,'max_sec':m.MAX_SECONDS,'excluded_count':len(ex)}))
