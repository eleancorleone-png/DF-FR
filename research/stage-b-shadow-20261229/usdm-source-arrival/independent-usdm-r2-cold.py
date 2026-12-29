import json,sqlite3,hashlib,stat,sys
from pathlib import Path
from decimal import Decimal
R=Path(__file__).resolve().parent;P=R/'one-shot-live-r2-001';checks=0
def ck(x):
 global checks
 checks+=1
 if not x:raise AssertionError
def rd(n):
 f=P/n;ck(f.is_file() and not f.is_symlink() and stat.S_IMODE(f.stat().st_mode)==0o600);return json.loads(f.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
try:
 ck(stat.S_IMODE(P.stat().st_mode)==0o700)
 l=rd('prelock.json');h=sha(P/'prelock.json');ck(h=='9dc11acfeec46d214bcd128bb2a35a7bff6aee356f6a674dc078763039504710' and all(sha(Path(k))==v for k,v in l['code_pins'].items()))
 a=rd('metadata-reservation.json');m=rd('metadata-lock-private.json');b=rd('ws-reservation.json');ck(a['prelock_sha256']==b['prelock_sha256']==m['prelock_sha256']==h and a['reserved_mono_ns']<m['locked_mono_ns']<b['reserved_mono_ns'] and sha(P/'metadata-private.json')==m['metadata_sha256'])
 meta=rd('metadata-private.json')
 ck(all(meta.get(k)==v for k,v in {'symbol':'SOLUSDT','pair':'SOLUSDT','contractType':'PERPETUAL','baseAsset':'SOL','quoteAsset':'USDT','marginAsset':'USDT','status':'TRADING'}.items()))
 f={x['filterType']:x for x in meta['filters']};ck(len(f)==len(meta['filters']))
 for k,fields in [('PRICE_FILTER',('minPrice','maxPrice','tickSize')),('LOT_SIZE',('minQty','maxQty','stepSize'))]:
  vals=[Decimal(f[k][z]) for z in fields];ck(all(x.is_finite() and x>0 for x in vals) and vals[0]<=vals[1] and vals[2]<=vals[1])
 nn=f.get('MIN_NOTIONAL',f.get('NOTIONAL'));y=Decimal(nn.get('notional',nn.get('minNotional')));ck(y.is_finite() and y>0)
 mt=rd('metadata-technical.json');w=rd('ws-technical.json');ck(mt['status']=='PASS_METADATA_IDENTITY_ONLY' and mt['identity_matches']==mt['metadata_attempts']==1 and mt['ws_connections']==0)
 ck(w['status']=='HOLD_DEADLINE_NO_RETRY' and w['connected'] is True and w['ws_connections']==1 and w['closed']==2 and w['duplicate']==0 and w['initial_label_skips']==43 and w['unclosed']==126)
 for k in ['raw_market_values_output','economic_values_output','derived_economic_hashes_output','real_orders','virtual_fills']:ck(w[k]==0)
 ck(w['absolute_clock']=='HOLD' and w['source_delay']=='UNKNOWN' and w['qualification']=='NOT_EVALUATED')
 dbp=P/'live.sqlite';ck(stat.S_IMODE(dbp.stat().st_mode)==0o600 and not dbp.is_symlink())
 with sqlite3.connect(dbp.as_uri()+'?mode=ro',uri=True) as db:
  ck(db.execute('pragma integrity_check').fetchone()[0]=='ok' and not db.execute('pragma foreign_key_check').fetchall())
  ck(db.execute('select scope,source,capacity from meta').fetchone()==('USDM_ARRIVAL_SOURCE_ONLY',l['ws'],3))
  r=db.execute('select open_ms,event_ms,generation,segment,record_index,received_mono,bar,envelope,receipt,witness_mono from observations order by seq').fetchall();ck(len(r)==2 and [x[4] for x in r]==[1,2])
  for x in r:
   a,e,g,s,i,rx,bar,env,receipt,witness=x
   k=json.loads(bar);p=json.loads(env);wire=json.loads(p['wire_text'])
   ck(wire==p['payload'] and k==wire['k'] and wire['s']==k['s']=='SOLUSDT' and k['i']=='1m' and k['x'] is True and ('st' not in wire or type(wire['st']) is int and wire['st']==1))
   ck(k['t']==a and k['T']==a+59999 and a%60000==0 and wire['E']==e and e>=k['T'] and rx==p['received_mono_ns'] and witness>rx)
   ck(json.loads(receipt)=={'technical_index':i,'scope':'SOURCE_ONLY'})
   v={z:Decimal(k[z]) for z in 'ohlcvq'};ck(all(z.is_finite() and z>=0 for z in v.values()) and 0<v['l']<=min(v['o'],v['c'])<=max(v['o'],v['c'])<=v['h'])
  ck(r[1][0]==r[0][0]+60000 and r[1][1]>r[0][1] and r[1][5]>r[0][9] and r[1][2:4]==r[0][2:4])
  ck(db.execute('select state from sessions').fetchall()==[('INTERRUPTED',)])
  ck(db.execute('select state,last_index from segments').fetchall()==[('INTERRUPTED',2)])
  q=dict(db.execute('select name,n from quality'));ck(q['conflict']==q['duplicate']==q['gap']==q['invalid']==q['witness_missing']==0)
  ck(w['journal']['closed_unique_records']==w['journal']['persisted_commit_witnesses']==w['journal']['committed_consumer_receipts']==2)
 out={'status':'PASS_INDEPENDENT_USDM_PARTIAL_SOURCE_ONLY_HOLD','checks':checks,'metadata_identity_verified':True,'metadata_attempts_receipt':1,'ws_connections_receipt':1,'persisted_closed_records':2,'commit_witnesses':2,'source_labels_contiguous':True,'source_target_reached':False,'closure':'HOLD_DEADLINE_NO_RETRY','absolute_clock':'HOLD','formal_qualification':'NOT_EVALUATED','discarded_frame_counts_receipt_only':True,'new_connections':0,'raw_values_output':0,'economic_values_output':0,'derived_hashes_output':0,'real_orders':0}
 with (R/'independent-usdm-r2-cold.json').open('x') as f:json.dump(out,f,sort_keys=True);f.write('\n')
 print(json.dumps(out,sort_keys=True))
except Exception:
 print(json.dumps({'status':'HOLD_INDEPENDENT_USDM_CHECK','checks':checks,'new_connections':0,'raw_values_output':0,'economic_values_output':0}));sys.exit(1)

