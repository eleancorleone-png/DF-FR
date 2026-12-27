"""Programmatic aggregate Owner projection from actual immutable completed backend.
No raw prices, source rows, orders, account IDs or credentials emitted."""
import json,sqlite3,hashlib
from pathlib import Path
from fractions import Fraction as F
import backend as B
P=Path(__file__).resolve().parent
db=P/'actual-pipeline-v2-private.sqlite'
assert hashlib.sha256(db.read_bytes()).hexdigest()=='fcd556473ba969d6c58ed142ea41e0c145790f94f988e3f5572ad730faa2b255'
d=sqlite3.connect(f'file:{db}?mode=ro',uri=True)
try:records=d.execute('select job,idx,payload from outputs order by job,idx').fetchall()
finally:d.close()
sources=B.S.read_sources();data=[];checks=0
for job,idx,body in records:
 x=json.loads(body);r=x['summary'];a=r['asset'];cap=F(r['capital'])
 marks,rates=sources[a];rows=B.S.prepare(x['events'],B.S.TIMES,marks,rates)
 cash=cap;nav=[cap]
 for t,before,q,delta,px,fee,mark,rate,next_rate in rows:
  if delta:cash-=delta*px+fee
  cash-=q*rate;nav.append(cash+q*mark)
 assert (nav[-1]-cap)/cap==F(x['metrics']['return']['value']);checks+=1
 # Display daily endpoints of exact hourly series, not full curve or raw market source.
 daily=[nav[i] for i in range(0,len(nav),24)];assert len(daily)==15 and daily[-1]==nav[-1];checks+=1
 p=nav[0];dd=F(0)
 for v in nav:p=max(p,v);dd=max(dd,1-v/p)
 assert dd==F(x['metrics']['drawdown']['value']);checks+=1
 def metric(key):
  z=x['metrics'][key]
  return None if z['value'] is None else float(F(str(z['value'])))
 data.append({'case_id':x['case_id'],'asset':a,'capital':int(cap),'mode':r['mode'],'policy':r['policy'],'qualification':'HOLD','fill_truth':'UNKNOWN','historical_rule_truth':'UNKNOWN','proxy_orders':r['proxy_order_count'],'return':metric('return'),'drawdown':metric('drawdown'),'hourly_mean_over_sd':metric('mean_over_sd'),'hourly_sd':metric('hourly_sd'),'win_rate':metric('win_rate'),'fee_over_cap':r['fee_over_cap'],'funding_over_cap':r['funding_over_cap'],'embedded_cost_over_cap':r['embedded_cost_over_cap'],'turnover_over_cap':r['total_order_notional_over_cap'],'closed_cycles':int(metric('closed_cycles')),'daily_nav_over_cap':[float(v/cap) for v in daily],'result_sha256':hashlib.sha256(body.encode()).hexdigest()})
assert len(data)==len({x['case_id'] for x in data})==64
assert all(x['qualification']=='HOLD' and x['fill_truth']=='UNKNOWN' for x in data)
out={'source_ref':'1d2a8d70df0a4dc9ea9a688f2edc0b864185c613','window_start_utc':'2026-09-10T00:00:00Z','window_end_utc':'2026-09-24T00:00:00Z','rows':data}
b=(json.dumps(out,sort_keys=True,separators=(',',':'))+'\n').encode()
p=P/'owner-case-metric-projection-private.json';p.write_bytes(b)
print('projected',len(data),'daily samples',len(data)*15,'return/curve/dd checks',checks,'sha',hashlib.sha256(b).hexdigest())
