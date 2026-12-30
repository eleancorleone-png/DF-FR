"""Read-only synthetic contract bridge, NOT a live runner or catalog authority.
Combines existing R2 planner/proof, parameterized UM source config/parser,
R1 shared route/writer interface and existing UM technical consumer.
"""
import sys,json,time,hashlib,importlib.util
from dataclasses import dataclass
from pathlib import Path
H=Path.home();R=Path(__file__).resolve().parent
N=H/'df-fr-market-scale-native-20261230-synthetic'
P=H/'df-fr-usdm-parameterized-source-20261229-private/service.py'
T=H/'df-fr-shared-transport-r2-20261229-private/transport_r2.py'
MARK=H/'df-fr-usdm-mark-field-service-r2-20261229-private/service.py'
PINS={P:'8155ec6a327086561ad52043747905c8bb1983f804e108404cbdd60ffe4b1c38',T:'d345c7dab19f90685f274426e3f5be8264357b13c8cfd4e375854c43c2daedc3',N/'scale.py':'0c11a43b8b7ab80118bae052a3b12e3a2425eab88c6e4fb88039eadb4f0dba35',N/'shared_bridge.py':'e5e6eca28a377fe9e9292ad9902f99c76ad00514edf9295f4c730fabf691cf74',N/'journal_candidate.py':'7a337880a140beceb53697be572e632d2b259d25d0b903e6f015689665756fc1',MARK:'54ddd04675f5a583ec161684d0d30d1fbf0fd2abe0f2f7e9125cad8d29d3089c'}
UM_GET='https://fapi.binance.com/fapi/v1/exchangeInfo'
CM_GET='https://dapi.binance.com/dapi/v1/exchangeInfo'
UM_WS='wss://fstream.binance.com/market/stream?streams='
AGE=600*10**9;PAIR_SPAN=60*10**9
def need(x,c='CONTRACT'):
 if not x:raise ValueError(c)
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def load(n,f):
 need(f.is_file() and not f.is_symlink() and sha(f)==PINS[f],'PIN')
 spec=importlib.util.spec_from_file_location(n,f);m=importlib.util.module_from_spec(spec);sys.modules[n]=m;spec.loader.exec_module(m);return m
def modules():
 need(all(sha(f)==h for f,h in PINS.items()),'PIN')
 p=load('um_existing_parameterized',P);s=p.load('um_existing_source',p.OLD)
 need(all(f.is_file() and not f.is_symlink() and sha(f)==v for f,v in {**p.PINS,**s.PINS,**s.D.PINS}.items()),'TRANSITIVE_PIN')
 return p,s,load('um_combined_r2',N/'scale.py'),load('um_shared_route_r1',N/'shared_bridge.py')
@dataclass(frozen=True)
class Stamp:
 role:str;endpoint:str;clock_id:str;boot_id:str;start_mono:int;end_mono:int;start_wall:int;end_wall:int;http_status:int;complete:bool;scope:str;raw_sha256:str
def stamp_ok(x,role,url):
 return (type(x)is Stamp and x.role==role and x.endpoint==url and x.scope=='SYNTHETIC_CONTRACT_ONLY' and type(x.raw_sha256)is str and len(x.raw_sha256)==64 and all(z in '0123456789abcdef' for z in x.raw_sha256) and x.http_status==200 and x.complete is True and type(x.clock_id)is str and bool(x.clock_id) and type(x.boot_id)is str and bool(x.boot_id) and all(type(v)is int for v in (x.start_mono,x.end_mono,x.start_wall,x.end_wall)) and 0<=x.start_mono<=x.end_mono and 0<=x.start_wall<=x.end_wall and x.end_mono-x.start_mono<=25*10**9 and x.end_wall-x.start_wall<=25*10**9)
def full_raw(raw):
 need(type(raw)is bytes and 0<len(raw)<=16*1024**2,'FULL_DIRECTORY_RAW')
 def pairs(xs):
  d=dict(xs);need(len(d)==len(xs),'DUPLICATE_JSON');return d
 try:return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('NONFINITE_JSON')))
 except (ValueError,UnicodeError,TypeError,RecursionError):raise ValueError('FULL_DIRECTORY_JSON') from None
def all_symbols(raw,role,S):
 need(type(raw)is dict and type(raw.get('symbols'))is list and len(raw['symbols'])>0,'FULL_DIRECTORY')
 rows=raw['symbols'];out=set()
 for row in rows:
  need(type(row)is dict and type(row.get('symbol'))is str and S.SYM.fullmatch(row['symbol']) and row['symbol'] not in out,'FULL_DIRECTORY_SYMBOL')
  # Every symbol, not a tradable/eligible subset. Identity schema must
  # independently agree with the requested endpoint family.
  need(all(type(row.get(k))is str and row[k] for k in ('baseAsset','quoteAsset','marginAsset','contractType')),'FULL_DIRECTORY_METADATA')
  if role=='UM':need(type(row.get('status'))is str and 'contractStatus' not in row,'UM_DIRECTORY_ROLE')
  else:need(type(row.get('contractStatus'))is str and 'status' not in row and 'contractSize' in row and S.finite(row['contractSize']) is not None,'CM_DIRECTORY_ROLE')
  out.add(row['symbol'])
 return frozenset(out)
@dataclass(frozen=True)
class PairProof:
 proof:object;um:Stamp;cm:Stamp;um_raw:bytes;cm_raw:bytes
 def valid(self,symbol,rx_mono,rx_wall,boot,clock):
  return (boot==self.um.boot_id==self.cm.boot_id and clock==self.um.clock_id==self.cm.clock_id and self.proof.unique_um(symbol,rx_mono,clock) and all(type(rx_wall)is int and 0<=rx_wall-z.end_wall<=AGE for z in (self.um,self.cm)))
def bind_pair(S,um_raw,um_stamp,cm_raw,cm_stamp):
 need(stamp_ok(um_stamp,'UM',UM_GET) and stamp_ok(cm_stamp,'CM',CM_GET),'DIRECTORY_RECEIPT_SCOPE')
 a,b=um_stamp,cm_stamp
 need(type(um_raw)is bytes and type(cm_raw)is bytes and hashlib.sha256(um_raw).hexdigest()==a.raw_sha256 and hashlib.sha256(cm_raw).hexdigest()==b.raw_sha256,'STAMP_RAW_BINDING')
 need(a.clock_id==b.clock_id and a.boot_id==b.boot_id and ((a.end_mono<b.start_mono and a.end_wall<b.start_wall) or (b.end_mono<a.start_mono and b.end_wall<a.start_wall)),'DIRECTORY_EPOCH')
 need(max(a.end_mono,b.end_mono)-min(a.start_mono,b.start_mono)<=PAIR_SPAN and max(a.end_wall,b.end_wall)-min(a.start_wall,b.start_wall)<=PAIR_SPAN,'DIRECTORY_PAIR_SPAN')
 u=all_symbols(full_raw(um_raw),'UM',S);v=all_symbols(full_raw(cm_raw),'CM',S)
 # Unchanged existing R2 pure uniqueness predicate. Receipt authority here
 # intentionally only synthetic; future live input must independently pin
 # exact raw bytes, source endpoint, completeness, observed clocks and boot.
 pp=S.SyntheticCatalogProof(a.clock_id,u,v,a.end_mono,b.end_mono,AGE,True,True)
 return PairProof(pp,a,b,um_raw,cm_raw)
def require_same_pair(S,pair):
 need(type(pair)is PairProof and pair==bind_pair(S,pair.um_raw,pair.um,pair.cm_raw,pair.cm),'PAIR_RAW_BINDING')
def choose(p,s,S,um_raw,pair,excluded,budget,now_mono,now_wall,boot,clock):
 require_same_pair(S,pair)
 need(type(um_raw)is bytes and um_raw==pair.um_raw,'UM_RAW_BINDING')
 um_info=full_raw(um_raw)
 need(type(budget)is int and 1<budget<=30 and type(excluded)is frozenset,'BOUNDED_BUDGET_OR_EXCLUSIONS')
 norm=S.catalog('UM',um_info['symbols'],now_wall//1000000)
 good=[];configs={}
 for i in norm:
  if not i.eligible or i.product!='USDM_PERPETUAL' or i.base in excluded or not pair.valid(i.symbol,now_mono,now_wall,boot,clock):continue
  ident={'venue':'BINANCE','product':'USDM_PERPETUAL','symbol':i.symbol,'base_asset':i.base,'quote_asset':i.quote,'settle_asset':i.settlement,'contract_family':'LINEAR','source_id':'BINANCE.USDM.PUBLIC','asset_key':None}
  mid=p.digest({k:ident[k]for k in sorted(ident)if k not in ('source_id','asset_key')})
  fake={'USDM_PERPETUAL':{'schema':'df-fr/research-universe-proposals/v1','selected_market_ids':[mid],'rows':[{'market_id':mid,'identity':ident,'disposition':'RESEARCH_OBSERVATION_PROPOSAL_ONLY','execution_authorized':False,'formal_qualification':'NOT_EVALUATED','compatible_material_ids':[]}]}}
  try:cfg=p.source_config(fake,um_info,s.D.positive)
  except Exception:continue
  configs[i.symbol]=cfg;good.append(i)
 plans,defer=S.plan(good,budget,budget);need(len(plans)==1 and 1<len(plans[0][1])<=budget,'NO_COMPATIBLE_BATCH')
 return [configs[i.symbol]for i in plans[0][1]]
def bind_routes(p,s,S,B,pair,configs,excluded,budget,now_mono,now_wall,boot,clock):
 need(type(configs)is list and 1<len(configs)<=30,'BATCH')
 need(configs==choose(p,s,S,pair.um_raw,pair,excluded,budget,now_mono,now_wall,boot,clock),'ROUTE_CONFIG_RAW_BINDING')
 symbols=[cfg['identity']['symbol'] for cfg in configs]
 need(len(symbols)==len(set(symbols)) and all(x in pair.proof.um_symbols and x not in pair.proof.cm_symbols for x in symbols),'AMBIGUOUS_BATCH')
 url=UM_WS+'/'.join(x.lower()+'@kline_1m' for x in symbols)
 out=[]
 for cfg in configs:
  x=cfg['identity'];symbol=x['symbol']
  need(x['product']=='USDM_PERPETUAL' and x['contract_family']=='LINEAR' and x['quote_asset']==x['settle_asset']=='USDT','UM_IDENTITY')
  select=p.select_parser(s,symbol)
  def guard(raw,symbol=symbol):return type(raw)is dict and raw.get('s')==symbol and ('st' not in raw or type(raw['st'])is int and raw['st']==1)
  def parse(expected,wire,rx_wall,rx_mono,cw,cn,idx,lw,symbol=symbol,select=select):
   need(expected==symbol and pair.valid(symbol,rx_mono,rx_wall,boot,clock),'UNIQUE_UM_DIRECTORY_UNKNOWN_OR_STALE')
   return select(s.P,wire,rx_wall,rx_mono,cw,cn,idx,lw)
  source=url+'#lane='+symbol;need(len(source)<=1024,'SOURCE_BINDING')
  out.append(B.BoundRoute('SYNTH_UM_COMBINED',('UM',symbol),source,symbol,symbol.lower()+'@kline_1m',parse,s.P.safe_json,guard))
 return out,s.technical_consumer
