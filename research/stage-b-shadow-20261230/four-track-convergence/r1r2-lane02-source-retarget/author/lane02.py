"""Exact lane02 adapter for the already verified lane03 read-only observer.

No runner, no source requests, no service mutation. Only a fresh verifier
namespace is retargeted; decision/settlement/SQLite logic remains unchanged.
"""
import hashlib,json,stat,types
from pathlib import Path
H=Path.home();BASE=H/'df-fr-shared-arrival-journal-20261229-private'
LANE=BASE/'spot-expansion-r2/lane-02'
SERVICE='df-fr-spot-expansion-lane02.service'
SOURCE_CODE=BASE/'spot-expansion-r2/service.py'
SOURCE_PIN='1bce307c02b544d48c60e63e05b377a17c14692e23443f28cfa76fb9a483dc78'
UNIT=H/'.config/systemd/user/df-fr-spot-expansion-lane02.service'
UNIT_PIN='d67fdb3db7710b07e616810f312ad8bbfd98cbcfa57e4476537e28c7900896a1'
S=H/'df-fr-wide-shadow-seeds-20261229-private/candidate-seeds.json'
INPUTS={H/'df-fr-combined-source-capacity-20261229-private/technical-proposals.private.json',H/'df-fr-universe-spot-narrow-20261229-private/metadata.private.json',H/'df-fr-universe-spot-narrow-20261229-private/shortlist.private.json',BASE/'spot-parameterized-r1/lane-01/binding.private.json',H/'df-fr-usdm-parameterized-source-20261229-private/lane-002/config.private.json',H/'df-fr-coinm-source-20261229-private/perp/binding.private.json',H/'df-fr-coinm-source-20261229-private/dated/binding.private.json'}
CODE_PINS={str(BASE/'spot-parameterized-r1/service.py'):'08dcd21e525eb9ab24d0913147261f89ce70d592c2a91d8199c7c2aa34a0d98d',str(H/'df-fr-shared-transport-r2-20261229-private/transport_r2.py'):'d345c7dab19f90685f274426e3f5be8264357b13c8cfd4e375854c43c2daedc3',str(H/'df-fr-combined-source-capacity-20261229-private/metadata-proposals-technical.json'):'a3a4d7ecf8ea24d8d532e47b931a3c63b843335f860a48ad69a5548d27a70812'}
def need(v,m):
 if not v:raise ValueError(m)
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):
 need(p.is_file() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o600,'PRIVATE')
 return json.loads(p.read_bytes())
def identity_id(x):
 return hashlib.sha256(json.dumps({k:x[k] for k in x if k not in ('asset_key','source_id')},sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')).hexdigest()
def validate_source_contract(b,p,a,other_identity,ids,code_hash=SOURCE_PIN):
 need(p['private_config']==b and p['code_sha256']==code_hash,'SOURCE_LOCK')
 need(a=={'status':'OWNER_AUTHORIZED_ONE_NEW_SPOT_REFERENCE_SOURCE_ONLY','lane':'lane-02','service_code_sha256':code_hash},'SOURCE_AUTH')
 i=b['identity'];sym=i['symbol'];base=i['base_asset']
 need(i=={'venue':'BINANCE','product':'SPOT','symbol':sym,'base_asset':base,'quote_asset':'USDT','settle_asset':'USDT','contract_family':'NONE','source_id':'BINANCE.SPOT.PUBLIC','asset_key':None} and base not in ('BTC','ETH','SOL') and sym==base+'USDT' and b['market_id']==identity_id(i) and b['source']=='wss://data-stream.binance.vision:443/ws/'+sym.lower()+'@kline_1m','SOURCE_DOMAIN')
 need(other_identity['product']=='SPOT' and base!=other_identity['base_asset'] and sym!=other_identity['symbol'],'DISTINCT_MARKET_DOMAIN')
 need(b['scope']=='ARRIVAL_REFERENCE_LOCAL_SOURCE_ONLY' and b['interval_seconds']==60 and b['status_freshness']=='SNAPSHOT_ONLY_NOT_CONTEMPORANEOUS' and b['fees']==['0','1/400'] and b['formal_qualification']=='NOT_EVALUATED' and b['actual_service_consumption']=='NOT_CONNECTED','SOURCE_SCOPE')
 need(b['candidate_ids']==ids and len(ids)==len(set(ids))==12,'SOURCE_BASELINE')
 return b
def source_binding():
 need(h(SOURCE_CODE)==SOURCE_PIN and h(UNIT)==UNIT_PIN and h(BASE/'journal.py')=='0480500ca1190c976b0e72642b1afaf8bca41170059ba1e9d91793211d2465bc','SOURCE_CODE')
 b=read(LANE/'binding.private.json');p=read(LANE/'prelock.private.json');a=read(LANE/'start-authorized.json')
 need(set(p)=={'private_config','private_input_sha256','code_sha256','source_pins'},'SOURCE_PRELOCK_SCHEMA')
 need(set(p['private_input_sha256'])==set(map(str,INPUTS)) and all(h(Path(k))==v for k,v in p['private_input_sha256'].items()),'SOURCE_PRIVATE_PINS')
 need(p['source_pins']==CODE_PINS and all(h(Path(k))==v for k,v in CODE_PINS.items()),'SOURCE_CODE_PINS')
 need(h(S)=='029cc1099e93a69741486885f02f0e3258c87ff64c81d7ec5548dd793634c902','SEED_PIN')
 ids=sorted(r['native_candidate_id'] for r in json.loads(S.read_bytes())['rows'])
 other=read(BASE/'spot-metadata-refresh-lane-r1/lane-03/binding.private.json')['identity']
 return validate_source_contract(b,p,a,other,ids)
def retarget(base):
 # Caller must freshly construct the independently pinned source_module each
 # time. Preserve all already checked row, continuity and witness functions.
 names={'need','read','store','service_witness','source_unheld','guard','validate_source_contract','source_binding','check_row','snapshots','active_segment_matches','alarm'}
 const={'BASE','LANE','SERVICE','SOURCE_CODE','SOURCE_PIN','UNIT','UNIT_PIN'}
 need(set(vars(base))==names|const,'VERIFIER_SHAPE')
 ctx=base.snapshots.__globals__
 need(all(getattr(base,k).__globals__ is ctx for k in names),'FRESH_COMMON_VERIFIER')
 need(base.LANE==BASE/'spot-metadata-refresh-lane-r1/lane-03' and base.SERVICE=='df-fr-spot-metadata-lane03.service','ORIGINAL_VERIFIER_SCOPE')
 need(base.source_unheld.__defaults__==(base.LANE,) and base.guard.__defaults__[-2:]==(base.service_witness,base.source_unheld),'ORIGINAL_GUARD_CAPTURE')
 for k in const:ctx[k]=globals()[k]
 base.source_unheld.__defaults__=(LANE,)
 ctx['source_binding']=source_binding;ctx['validate_source_contract']=validate_source_contract
 return types.SimpleNamespace(**{k:ctx[k] for k in names|const})
