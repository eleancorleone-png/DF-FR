from pathlib import Path
import json,hashlib,decimal
base=Path.home()/'df-fr-binance-um-announcement-rules-20270101-reference-r1'
n=0
def ck(b):
 global n
 assert b;n+=1
for f,h in [('reference.json','a19db341cce4226f09ec03b0e8453673c87f35e255211911b6401ca85f7d0d62'),('REVIEW.md','93192d9c092be88cead7cac58fa94a5e7355bcb2b706b5e5d524a1acbffdddd8')]:ck(hashlib.sha256((base/f).read_bytes()).hexdigest()==h)
x=json.loads((base/'reference.json').read_text())
# Independently enumerated original English official announcement lines 148-176.
expected=[
('MANTRA FOGO RVN SKL HYPER KNC MANTA PROM',
[(5000,'21-50','1.50'),(10000,'11-20','2.50'),(20000,'6-10','5.00'),(50000,'5','10.00'),(250000,'4','12.50'),(500000,'3','16.67'),(7500000,'2','25.00'),(12500000,'1','50.00')],
[(5000,'21-25','2.00'),(10000,'11-20','2.50'),(20000,'6-10','5.00'),(50000,'5','10.00'),(100000,'4','12.50'),(250000,'3','16.67'),(2500000,'2','25.00'),(5000000,'1','50.00')]),
('RECALL JELLYJELLY OPN IN INX TNSR JOE WAXP BANK',
[(5000,'11-20','2.50'),(10000,'6-10','5.00'),(60000,'5','10.00'),(70000,'4','12.50'),(250000,'3','16.67'),(2500000,'2','25.00'),(5000000,'1','50.00')],
[(10000,'6-10','5.00'),(60000,'5','10.00'),(70000,'4','12.50'),(250000,'3','16.67'),(2500000,'2','25.00'),(5000000,'1','50.00')]),
('BULLA',
[(50000,'5','10.00'),(70000,'4','12.50'),(150000,'3','16.67'),(2500000,'2','25.00'),(5000000,'1','50.00')],
[(50000,'4','12.50'),(100000,'3','16.67'),(2500000,'2','25.00'),(5000000,'1','50.00')])]
ck(len(x['groups'])==3)
for d,(symbols,old,new) in zip(x['groups'],expected):
 ck(d['symbols']==[s+'USDT' for s in symbols.split()])
 for key,rows in [('previous',old),('scheduled_new',new)]:
  ck(len(d[key])==len(rows));lo=0
  for z,(hi,label,rate) in zip(d[key],rows):
   ck(z['notional_floor_usdt_exclusive']==lo);ck(z['notional_cap_usdt_inclusive']==hi)
   ck(z['disclosed_leverage_label']==label);ck(z['maintenance_margin_rate_pct']==rate)
   lo=hi
ck(x['published_display']=='2026-12-29 06:00' and x['publication_timezone']=='NOT_EXPLICIT_IN_DISPLAY')
ck(x['scheduled_start_utc']=='2026-12-31T06:30:00Z' and x['completion']=='APPROX_ONE_HOUR_NOT_WITNESSED')
ck(x['currentness'].startswith('UNKNOWN') and x['economic_admission'].startswith('HOLD'))
ck('maintenance_amount_or_cum' in x['not_disclosed'] and 'unrounded_rate' in x['not_disclosed'] and 'account_notional_coefficient' in x['not_disclosed'])
ck(x['coverage']=='NAMED_AFFECTED_SYMBOLS_ONLY_PARTIAL_VENUE' and x['data_class']=='PUBLIC_OFFICIAL_RULE_FACTS_NOT_MARKET_OBSERVATIONS')
report={'status':'GO_OFFICIAL_PARTIAL_ANNOUNCED_RULE_FACTS_ONLY','checks':n,'groups':3,'symbols':18,'previous_tiers':20,'new_tiers':18,'actual_rule_currentness':'UNKNOWN','economic_admission':'HOLD','market_data_requests':0,'account_requests':0,'real_orders':0}
print(json.dumps(report,sort_keys=True));(Path(__file__).parent/'cold-technical.json').write_text(json.dumps(report,sort_keys=True)+'\n')
