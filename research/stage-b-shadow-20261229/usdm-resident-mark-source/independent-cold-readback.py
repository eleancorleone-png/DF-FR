import sqlite3,json,stat,pathlib
r=pathlib.Path('/home/northstarlab/df-fr-usdm-mark-field-service-20261229-private')
n=0
def ck(x):
 global n
 assert x
 n+=1
ck(stat.S_IMODE(r.stat().st_mode)==0o700)
ck(not (r/'start-authorized.json').exists())
ck(not (r/'events.sqlite').exists())
ck(not (r/'permanent-hold.json').exists())
ds=sorted(r.glob('synthetic-*/events.sqlite'));ck(len(ds)==16)
for p in ds:
 ck(stat.S_IMODE(p.stat().st_mode)==0o600)
 db=sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True)
 ck(db.execute('PRAGMA quick_check').fetchall()==[('ok',)])
 ck(not db.execute('PRAGMA foreign_key_check').fetchall())
 ck(db.execute('SELECT scope,field_kind FROM meta').fetchall()==[('SYNTHETIC_CONTROL','MARK_INDEX_INDICATIVE_FUNDING')])
 rows=db.execute('SELECT event_ms,g,segment,received_mono,witness_mono,raw,canonical,next_funding_ms,schedule_pre_event,absolute_clock FROM observations ORDER BY seq').fetchall()
 prev=None
 for e,g,seg,rx,w,raw,c,t,tf,absclock in rows:
  x=json.loads(raw);ck(json.loads(c)==x and x['e']=='markPriceUpdate' and x['st']==1 and x['s']=='SOLUSDT')
  ck(e==x['E'] and t==x['T'] and tf==int(t>e))
  ck(absclock=='HOLD_ABSOLUTE_CLOCK_UNVERIFIED')
  ck(w is None or w>rx)
  if prev:
   ck(e>prev[0])
   ck(seg==prev[2]+int(g!=prev[1] or e-prev[0]>9000))
   if g==prev[1]:ck(prev[4] is not None and rx>prev[4])
  prev=(e,g,seg,rx,w)
 if 'synthetic-reconnect' in str(p):
  ck(len(rows)==4 and len({x[2] for x in rows})==3)
  ck(dict(db.execute('SELECT key,n FROM quality'))['duplicate']==2)
 if 'synthetic-witness' in str(p):
  ck(len(rows)==2 and rows[0][4] is None and rows[1][4] is not None)
 db.close()
out={'status':'PASS_INDEPENDENT_MARK_SOURCE_COLD_ONLY','checks':n,'synthetic_databases':len(ds),'live_marker':False,'live_db':False,'market_requests':0,'raw_market_values_output':0,'economic_values_output':0,'real_orders':0}
print(json.dumps(out,sort_keys=True))
