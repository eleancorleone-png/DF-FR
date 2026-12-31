"""Pure synthetic admission seam. No source reads, sockets, launch, or real authorization."""
import hashlib,json,ast
from pathlib import Path
H=Path.home()
PINS={H/'df-fr-pfr-spot-preheat-observer30-20270101-r3-private/observer.py':'52bfe9681709c30d62301b892ba9af160fb5cd278ee8f27060fc0b9b774dd128',H/'df-fr-pfr-spot-dual-shard-20270101-synthetic-r2/runtime.py':'05f8fba5c552e007fd89a22cb1d697653099b5c378a7a838a152a63ef232254d',H/'df-fr-pfr-spot-dual-shard-20270101-synthetic-r2/planner.py':'b247d3bca8b98df1db7669e6ec2e3263c458a9a4cf84ce8c8d9e1d747e96e98f',H/'df-fr-pfr-spot-preheat-resident-20270101-private-r3/combined.py':'14f733f33f3ea3ad72ed3a31833bcc6388a351e7a6fa854a1b3332f712d84ed8'}
SCOPE='PFR_DUAL30_TWO_INDEPENDENT_SPOT_SOURCE_ONLY_5400'
MIN_RUNWAY=1980*10**9
MAX_DURATION=5400*10**9
SELECTION=((0,0),(0,1),(1,0))
def need(v,m):
 if not v:raise ValueError(m)
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def check_pins():
 for p,h in PINS.items():need(p.resolve()==p and p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest()==h,'SOURCE_PIN')
 # Reuse exact strict_equal from parent source without importing/network.
 tree=ast.parse(next(p for p in PINS if p.name=='runtime.py').read_text())
 node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='strict_equal')
 c={};exec(compile(ast.Module(body=[node],type_ignores=[]),'strict_equal','exec'),c);return c['strict_equal']
same=check_pins()
# Exact reused original lane journal capacity, not aggregate pair capacity.
source=next(p for p in PINS if p.name=='combined.py').read_text()
need(source.count('j.init(db,SCOPE,512,source=source)')==1,'CAPACITY_SOURCE_ANCHOR')
SOURCE_LANE_CAPACITY=512
def admit(plan,pair,auth,slots,live,cut,prior_cut,*,scope='SYNTHETIC_ONLY'):
 need(scope=='SYNTHETIC_ONLY','ACTUAL_DISABLED')
 need(type(cut)is int and type(prior_cut)is int and 0<prior_cut<cut,'CLOCK')
 need(tuple(slots)==SELECTION,'PREDECLARED_SLOTS')
 need(type(plan)is dict and set(plan)=={'schema','boot','shards','lease_deadline','observed_cut'} and plan['schema']=='SYNTHETIC_DUAL_PRELOCK_PROJECTION','PLAN')
 need(type(plan['lease_deadline'])is int and plan['lease_deadline']-cut>=MIN_RUNWAY and type(plan['observed_cut'])is int and prior_cut<plan['observed_cut']<cut,'LEASE')
 shards=plan['shards'];need(len(shards)==2 and all(len(z['symbols'])==30 and z['shard']==i for i,z in enumerate(shards)),'SHARDS')
 syms=[x for z in shards for x in z['symbols']];need(len(set(syms))==60 and all(x.startswith('SYN') for x in syms),'SYNTHETIC_SYMBOLS')
 need(all(z['url']=='fixture://'+str(i)+'/'+','.join(z['symbols']) for i,z in enumerate(shards)),'SOURCE_URL')
 need(same(auth,{'schema':'SYNTHETIC_ROOT_AUTH_PROJECTION','scope':SCOPE,'shared_prelock_sha':digest(plan),'shards':2,'connections_reserved':2,'retries':0,'duration_seconds':5400}),'AUTH')
 need(set(pair)=={'schema','scope','shared_prelock_sha','pair_auth_sha','boot','parent','started_mono_ns','connections_reserved','retries'} and pair['schema']=='PFR_DUAL30_PAIR_ATTEMPT_V2' and pair['scope']==SCOPE and pair['shared_prelock_sha']==digest(plan) and pair['pair_auth_sha']==digest(auth) and pair['boot']==plan['boot'] and type(pair['connections_reserved'])is int and pair['connections_reserved']==2 and type(pair['retries'])is int and pair['retries']==0,'PAIR')
 need(type(pair['started_mono_ns'])is int and prior_cut<pair['started_mono_ns']<cut and pair['started_mono_ns']+MAX_DURATION-cut>=MIN_RUNWAY,'PAIR_RUNTIME')
 need(live['boot']==pair['boot'] and same(live['parent'],pair['parent']) and live['pair_active'] is True and live['pair_terminal'] is False,'PARENT')
 out=[]
 for shard,lane in slots:
  z=shards[shard];q=z['symbols'][lane];c=live['children'][shard]
  binding={'schema':'PFR_DUAL30_SHARD_BINDING_V1','scope':SCOPE,'shared_prelock_sha':digest(plan),'shard':z,'proof':'SYNTHETIC_PROOF_PROJECTION'}
  need(same(c['binding'],binding),'BINDING')
  t=c['ticket'];need(same(t,{'schema':'PFR_DUAL30_CHILD_LAUNCH_V2','scope':SCOPE,'pair_attempt_sha':digest(pair),'binding_sha':digest(binding),'shard':shard,'fds':t['fds'],'gate_fd':t['gate_fd'],'parent':pair['parent']}) and len(t['fds'])==len(set(t['fds']))==30 and t['gate_fd'] not in t['fds'],'TICKET')
  go={'schema':'PFR_DUAL30_CHILD_GO_V2','launch_ticket_sha':digest(t),'child':c['child']}
  need(same(c['go'],go) and same(c['start'],{'schema':'PFR_DUAL30_WORKER_START_V2','launch_go_sha':digest(go),'child':c['child'],'boot':pair['boot']}),'CHILD')
  need(c['active'] is True and c['terminal'] is False and c['parent']==pair['parent'] and c['child']!=pair['parent'],'CHILD_ACTIVE')
  row=c['lanes'][lane]
  need(row['source']==z['url']+'#lane='+q and row['symbol']==q and row['fd']==t['fds'][lane] and row['fence_owner']==pair['parent'] and row['fence_held'] is True and row['writer_active'] is True,'LANE_CUSTODY')
  need(row['boot']==pair['boot'] and row['state']=='ACTIVE' and type(row['generation'])is int and row['generation']>0 and type(row['segment'])is int and row['segment']>0,'EPOCH')
  need(type(row['connected'])is int and pair['started_mono_ns']<=row['connected']<cut and row['connected']+MAX_DURATION-cut>=MIN_RUNWAY,'RUNWAY')
  need(type(row['witnesses'])is int and row['witnesses']>=50 and row['contiguous'] is True and type(row['first_warmup_receive'])is int and type(row['last_witness'])is int and max(prior_cut,row['connected'])<row['first_warmup_receive']<row['last_witness']<cut,'FRESH_WARMUP')
  need(type(row['capacity'])is int and row['capacity']==SOURCE_LANE_CAPACITY and row['capacity']-row['witnesses']>=31,'CAPACITY')
  need(type(row['inode'])is list and len(row['inode'])==2 and all(type(x)is int and x>0 for x in row['inode']),'INODE')
  out.append({'shard':shard,'lane':lane,'source':row['source'],'generation':row['generation'],'segment':row['segment'],'child':c['child'],'inode':row['inode'],'worker_budget':{'warmup':49,'fresh_locks':30,'arms':5,'pending':2}})
 need(len({x['source'] for x in out})==len(out),'DISTINCT_LANES')
 need(len({tuple(x['inode']) for x in out})==len(out),'DISTINCT_SOURCE_DB')
 need(live['children'][0]['child']!=live['children'][1]['child'],'DISTINCT_CHILDREN')
 return {'status':'SYNTHETIC_ADMISSION_ONLY_ACTUAL_HOLD','workers':out,'real_orders':0,'source_requests':0}

def recheck(previous,plan,pair,auth,slots,live,cut,prior_cut):
 # Preserve admitted identities, epoch, and inode rather than accept a new
 # generation after a source reconnect. No attempt to reuse prior receipts.
 new=admit(plan,pair,auth,slots,live,cut,prior_cut)
 need(same(previous,new),'ADMITTED_EPOCH_OR_BINDING_CHANGED')
 return new
