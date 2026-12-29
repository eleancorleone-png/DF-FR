import hashlib,json,sqlite3,ast
from pathlib import Path
from fractions import Fraction as F
R=Path(__file__).parent
checks=0
def ck(x):
 global checks
 assert x
 checks+=1
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
pins=json.loads((R/'source-pins.json').read_text())
for k,v in pins['exact_files'].items():ck(sha(R/'df_fr_c'/k)==v['sha256'])
src=(R/'usdm_linear_fixture.py').read_text()
tree=ast.parse(src)
ck(not any(isinstance(n,ast.ImportFrom) and n.module in ('requests','socket','urllib') for n in ast.walk(tree)))
ck(src.index('with transaction(p,APP,"rw")')<src.index('L._apply_in_transaction(db,label,profile=profile)')<src.index('INSERT INTO source_facts')<src.index('audit(db,profile,facts,rc)',src.index('INSERT INTO source_facts')))
z=json.loads((R/'synthetic-economic-result.json').read_text())
counts=[0,0,0]
for p in sorted((R/'actual').glob('*.sqlite')):
 old=sha(p)
 s=1 if p.name.startswith('long') else -1
 r=1 if '-pos' in p.name else -1
 with sqlite3.connect(p.as_uri()+'?mode=ro&immutable=1',uri=True) as d:
  ck(d.execute('pragma integrity_check').fetchone()==('ok',))
  ck(not d.execute('pragma foreign_key_check').fetchall())
  a,b,c=[d.execute('select count(*) from '+t).fetchone()[0] for t in ('source_facts','events','postings')]
  ck((a,b,c)==(4,4,11));counts=[x+y for x,y in zip(counts,(a,b,c))]
  ck(d.execute('select count(*) from source_facts s join events e on s.linked_event=e.event_id where s.seq=e.seq').fetchone()[0]==4)
  ck(d.execute('select event_id,unit,sum(delta) from postings group by event_id,unit having sum(delta)<>0').fetchall()==[])
  rows={a:v for a,v in d.execute("select mock_account,amount from balances where unit='PAPER'")}
  ck(rows['wallet']==99978-11*s*r+2000*s and rows['storage']==0 and rows['fee-sink']==22 and sum(rows.values())==0)
  f=json.loads(d.execute('select payload from source_facts where seq=3').fetchone()[0])['facts']
  ck(F(f['quantity_base'])*F(f['funding_rate'])*F(f['mark_price'])*-100==-11*s*r)
  ck(F(f['quantity_base'])*F(f['funding_rate'])*F(f['index_price'])*-100==-9*s*r)
  ck(f['position_available_at']<f['funding_time']==f['mark_event_time']<=f['mark_available_at']<=f['processing_time'] and f['funding_time']<=f['rate_available_at']<=f['processing_time'])
  ck(d.execute('select count(distinct source_id) from source_facts').fetchone()[0]==4)
  for raw,linked in d.execute('select payload,linked_event from source_facts'):
   payload=json.loads(raw)
   ck(payload['target_event']==linked and payload['product']['rule_status']=='ARTIFICIAL_ASSUMPTION_NOT_VENUE_FACT')
 ck(sha(p)==old)
ck(counts==[16,16,44])
ck(z['market_requests']==z['real_orders']==z['virtual_exchange_fills']==z['frozen_reads']==0)
ck(len(z['negative_controls'])==12 and all(x['no_effect'] for x in z['negative_controls']))
result={'status':'PASS_SEPARATE_SEAT_SYNTHETIC_READONLY','checks':checks,'source_facts':counts[0],'effects':counts[1],'postings':counts[2],'db_unchanged':True,'negative_controls':'AUTHOR_RECEIPT_AND_FINAL_STATE_ONLY_NO_REPLAY','market_requests':0,'real_orders':0,'financial_effectiveness':'NOT_ESTABLISHED'}
(R/'independent-seat-receipt.json').write_text(json.dumps(result,sort_keys=True)+'\n')
print(json.dumps(result,sort_keys=True))
