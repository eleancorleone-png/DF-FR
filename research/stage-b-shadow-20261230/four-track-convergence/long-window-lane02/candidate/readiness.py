import json,os,time,stat,sqlite3,subprocess,hashlib
from pathlib import Path
H=Path.home();BASE=H/'df-fr-shared-arrival-journal-20261229-private';lane=BASE/'spot-expansion-r2/lane-02';unit=H/'.config/systemd/user/df-fr-spot-expansion-lane02.service';code=lane.parent/'service.py'
def need(v,m):
 if not v:raise ValueError(m)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def private(p):
 need(p.is_file() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o600,'PRIVATE')
 return json.loads(p.read_bytes())
def check():
 need(sha(code)=='1bce307c02b544d48c60e63e05b377a17c14692e23443f28cfa76fb9a483dc78' and sha(unit)=='d67fdb3db7710b07e616810f312ad8bbfd98cbcfa57e4476537e28c7900896a1','CODE_UNIT')
 need(sha(BASE/'journal.py')=='0480500ca1190c976b0e72642b1afaf8bca41170059ba1e9d91793211d2465bc','JOURNAL')
 b=private(lane/'binding.private.json');p=private(lane/'prelock.private.json');a=private(lane/'start-authorized.json')
 need(p['private_config']==b and p['code_sha256']==sha(code),'SOURCE_LOCK')
 need(a=={'status':'OWNER_AUTHORIZED_ONE_NEW_SPOT_REFERENCE_SOURCE_ONLY','lane':'lane-02','service_code_sha256':sha(code)},'AUTH')
 inputs={H/'df-fr-combined-source-capacity-20261229-private/technical-proposals.private.json',H/'df-fr-universe-spot-narrow-20261229-private/metadata.private.json',H/'df-fr-universe-spot-narrow-20261229-private/shortlist.private.json',BASE/'spot-parameterized-r1/lane-01/binding.private.json',H/'df-fr-usdm-parameterized-source-20261229-private/lane-002/config.private.json',H/'df-fr-coinm-source-20261229-private/perp/binding.private.json',H/'df-fr-coinm-source-20261229-private/dated/binding.private.json'}
 need(set(p['private_input_sha256'])==set(map(str,inputs)) and all(sha(Path(k))==v for k,v in p['private_input_sha256'].items()),'PRIVATE_INPUTS')
 pins={str(BASE/'spot-parameterized-r1/service.py'):'08dcd21e525eb9ab24d0913147261f89ce70d592c2a91d8199c7c2aa34a0d98d',str(H/'df-fr-shared-transport-r2-20261229-private/transport_r2.py'):'d345c7dab19f90685f274426e3f5be8264357b13c8cfd4e375854c43c2daedc3',str(H/'df-fr-combined-source-capacity-20261229-private/metadata-proposals-technical.json'):'a3a4d7ecf8ea24d8d532e47b931a3c63b843335f860a48ad69a5548d27a70812'}
 need(p['source_pins']==pins and all(sha(Path(k))==v for k,v in pins.items()),'SOURCE_PINS')
 i=b['identity'];j=private(BASE/'spot-metadata-refresh-lane-r1/lane-03/binding.private.json')['identity']
 need(i['venue']=='BINANCE' and i['product']=='SPOT' and i['base_asset'] not in ('BTC','ETH','SOL') and i['quote_asset']==i['settle_asset']=='USDT' and i['symbol']==i['base_asset']+'USDT' and i['symbol']!=j['symbol'] and b['source']=='wss://data-stream.binance.vision:443/ws/'+i['symbol'].lower()+'@kline_1m','IDENTITY')
 need(b['scope']=='ARRIVAL_REFERENCE_LOCAL_SOURCE_ONLY' and b['interval_seconds']==60 and b['status_freshness']=='SNAPSHOT_ONLY_NOT_CONTEMPORANEOUS' and b['fees']==['0','1/400'] and b['formal_qualification']=='NOT_EVALUATED' and len(b['candidate_ids'])==len(set(b['candidate_ids']))==12,'SCOPE')
 def sv():
  raw=subprocess.check_output(['systemctl','--user','show','df-fr-spot-expansion-lane02.service','-p','ActiveState','-p','SubState','-p','MainPID','-p','InvocationID','-p','ExecMainStartTimestampMonotonic','-p','FragmentPath'],text=True,timeout=3)
  q=dict(x.split('=',1) for x in raw.splitlines())
  start=int(q['ExecMainStartTimestampMonotonic'])*1000
  need(q['ActiveState']=='active' and q['SubState']=='running' and int(q['MainPID'])>0 and Path('/proc',q['MainPID']).exists() and Path(q['FragmentPath']).resolve()==unit.resolve() and start>0 and q['InvocationID'] and q['InvocationID']!='0'*32,'SERVICE')
  return q,start
 service,start=sv();cut=time.monotonic_ns()
 need(not (lane/'permanent-hold.json').exists(),'HOLD')
 db=lane/'live.sqlite';need(db.is_file() and not db.is_symlink() and stat.S_IMODE(db.stat().st_mode)==0o600,'DB')
 with sqlite3.connect(db.as_uri()+'?mode=ro',uri=True,timeout=3) as q:
  q.execute('pragma query_only=on');q.execute('begin')
  need(q.execute('pragma application_id').fetchone()==(0x4446524a,) and q.execute('pragma user_version').fetchone()==(1,) and q.execute('select scope,source from meta where singleton=1').fetchone()==(b['scope'],b['source']),'DB_BIND')
  need(q.execute("select count(*) from sessions where state='HOLD'").fetchone()==(0,) and q.execute("select count(*) from segments where state='HOLD'").fetchone()==(0,),'HISTORICAL_HOLD')
  g,s,n,cn=q.execute("select segments.generation,segments.segment,segments.last_index,sessions.connected_mono from segments join sessions using(generation) where segments.state='ACTIVE' and sessions.state='ACTIVE'").fetchone()
  need(q.execute("select count(*) from sessions where state='ACTIVE'").fetchone()==(1,) and q.execute("select count(*) from segments where state='ACTIVE'").fetchone()==(1,) and start<=cn<cut,'ACTIVE_GENERATION')
  rows=q.execute("select record_index,seq,open_ms,event_ms,received_mono,witness_mono from observations where generation=? and segment=? order by record_index",(g,s)).fetchall()
  need(len(rows)==n and all(v[0]==k for k,v in enumerate(rows,1)),'ROW_INDEX')
  need(all(type(x[-1])is int and cn<x[-2]<x[-1]<=cut and x[3]>=x[2]+59999 and x[2]%60000==0 for x in rows),'WITNESS_CLOCK')
  need(all(z[1]>x[1] and z[2]==x[2]+60000 and z[3]>x[3] and z[-2]>x[-1] for x,z in zip(rows,rows[1:])),'GAP_ORDER')
  q.rollback()
 need(sv()==(service,start) and not (lane/'permanent-hold.json').exists(),'SOURCE_CHANGED')
 age=(cut-cn)//10**9
 return {'status':'READY_TECHNICAL_NO_SOURCE_VALUE_VALIDATION' if n>=50 else 'WAIT_WARMUP','compatible_spot_source':True,'snapshot_status_NOT_CURRENT':True,'exact_private_binding_verified_locally':True,'active_segment_contiguous_rows':n,'active_segment_witness_rows':n,'required_rows':50,'nominal_seconds_to_rotation':23*3600-age,'raw_market_values_output':0,'economic_values_output':0,'private_hashes_output':0,'new_ws':0,'new_get':0,'actual_fills':0,'formal_qualification':'NOT_EVALUATED','absolute_clock':'HOLD'}
try:print(json.dumps(check(),sort_keys=True))
except ValueError as e: print(json.dumps({'status':'HOLD','reason':str(e),'new_ws':0,'new_get':0,'raw_market_values_output':0}))
except Exception:print(json.dumps({'status':'HOLD_READ_ONLY_UNKNOWN','new_ws':0,'new_get':0,'raw_market_values_output':0}))
