"""PFR market expansion: offline synthetic native writer capacity proof.
Reuses exact 2026-12-30 validated parser/bridge/journal/scale; no networking.
No live source, authorizations, credentials, or frozen inputs.
"""
import ast, hashlib, json, os, resource, shutil, sqlite3, sys, time
from contextlib import ExitStack
from decimal import Decimal, InvalidOperation
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BASE = Path('/home/northstarlab/df-fr-market-scale-native-20261230-synthetic')
PINS = {'journal_candidate.py':'7a337880a140beceb53697be572e632d2b259d25d0b903e6f015689665756fc1',
        'shared_bridge.py':'e5e6eca28a377fe9e9292ad9902f99c76ad00514edf9295f4c730fabf691cf74',
        'scale.py':'0c11a43b8b7ab80118bae052a3b12e3a2425eab88c6e4fb88039eadb4f0dba35',
        'capture.py':'4bcc7e9380e7a1b3fa449b90a4d2f8d774000da24961c69e3fe678cb2455d0b3',
        'parser.py':'f7b44eea4418b804c6660ae383a049110151671afae66ebcaac6e87a1da69ab6'}
assert all(not (BASE/p).is_symlink() and hashlib.sha256((BASE/p).read_bytes()).hexdigest()==h for p,h in PINS.items())
sys.path.insert(0,str(BASE))
import journal_candidate as J, shared_bridge as B, scale as S
J.R=ROOT
# Identical pure-function import boundary to prior native controls: do not run
# capture.py, which includes live transport code outside these AST nodes.
ns={'json':json,'Decimal':Decimal,'InvalidOperation':InvalidOperation}
nodes=[]
for n in ast.parse((BASE/'capture.py').read_text()).body:
    if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id=='ERRORS' for x in n.targets): nodes.append(n)
    if isinstance(n,(ast.ClassDef,ast.FunctionDef)) and n.name in ('ContractError','need','safe_json'):nodes.append(n)
exec(compile(ast.Module(body=nodes,type_ignores=[]),'<pinned-pure>','exec'),ns)
exec(compile((BASE/'parser.py').read_text(),'<pinned-parser>','exec'),ns)
parse,safe=ns['validate'],ns['safe_json']
T=1700000040000
RESERVE=10*1024**3 # already-existing physical reserve
BURST_STOP_S=6.0 # synthetic profiling guard, NOT a live safe threshold
TOTAL_TEST_TIME_S=35.0
BATCH_LIMIT=120 # hard bounded fixture budget; not a live target
CHECKS=[]
def check(k,cond):
    if not cond: raise AssertionError(k)
    CHECKS.append(k)
def meta(j):
    return {'symbol':f'PFRFIX{j:04d}TESTQ','baseAsset':f'PFRFIX{j:04d}','quoteAsset':'TESTQ',
            'status':'TRADING','isSpotTradingAllowed':True,'marginAsset':'TESTQ',
            'contractType':'PERPETUAL','filters':[{'filterType':'PRICE_FILTER','tickSize':'0.1'},{'filterType':'LOT_SIZE','stepSize':'0.01'}]}
def route(x,shard,product):
    return B.BoundRoute(shard,(product,x.symbol),'fixture:'+product+':'+x.symbol,x.symbol,x.stream,
            parse,safe,lambda raw:raw.get('s')==x.symbol and (product!='UM' or type(raw.get('st')) is int and raw.get('st')==1))
def wire(r,t,closed,bad=False):
    sym='WRONG' if bad else r.symbol
    raw={'e':'kline','E':t+60000,'s':sym,'k':{'s':sym,'t':t,'T':t+59999,'i':'1m',
    'x':closed,'o':'1','h':'2','l':'1','c':'2','v':'3','q':'4'}}
    if r.market_key[0]=='UM': raw['st']=1
    return json.dumps({'stream':r.stream,'data':raw},indent=1)
def consumer(state,event):
    return {'state':{'count':(state or {'count':0})['count']+1},
            'receipt':{'index':event['record_index']}}
def bench(width):
    # two products, separate routed shards, each shares one serial receiver
    mid=width//2
    ins=S.catalog('SPOT',[meta(j) for j in range(mid)],T)+S.catalog('UM',[meta(j) for j in range(mid,width)],T)
    plans,defer=S.plan(ins,width,width)
    check(f'plan-{width}',len(plans)==2 and not defer and sum(len(xs) for _,xs in plans)==width)
    root=ROOT/f'fixture-{width}';root.mkdir(mode=0o700)
    runtime0=time.perf_counter();sizes=[];rows=0;closed=0;opens=0;rounds=[];held=0;peer_after_hold=0
    for i,(prod,xs) in enumerate(plans):
        with ExitStack() as stack:
            cn,cw,lw=time.monotonic_ns(),time.time_ns(),0; lanes=[]
            for x in xs:
                r=route(x,f'fixture-{width}-{i}',prod[0]);p=root/(x.symbol+'.sqlite')
                J.init(p,'PFR_SYNTHETIC_PROFILE',100,source=r.source)
                w=stack.enter_context(r.writer(J,p,cn,cw,lw));lanes.append(B.Lane(r,w,consumer))
            bridge=B.SharedReceiveBridge(lanes,safe)
            initial=sum(l.writer.path.stat().st_size for l in lanes)
            for off in range(3):
                t0=time.perf_counter()
                for l in lanes:
                    rr=bridge.receive_once(lambda:wire(l.route,T+off*60000,False))
                    check(f'{width}-{i}-{off}-{l.route.stream}-open',rr['status']=='UNCLOSED_NOT_STORED')
                    opens+=1
                    rr=bridge.receive_once(lambda:wire(l.route,T+off*60000,True))
                    check(f'{width}-{i}-{off}-{l.route.stream}-closed',rr['status']=='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER' and rr['witness_persisted'])
                    closed+=1
                rounds.append(time.perf_counter()-t0)
            # Introduce one malformed lane after 3 valid bars. Its held state
            # must not prevent a peer on the same shard from witnessing.
            bad,peer=lanes[0],lanes[-1]
            rr=bridge.receive_once(lambda:wire(bad.route,T+3*60000,True,True))
            check(f'{width}-{i}-lanehold',rr['status']=='HOLD_SOURCE_CONTRACT')
            rr=bridge.receive_once(lambda:wire(bad.route,T+3*60000,True))
            check(f'{width}-{i}-skipheld',rr['status']=='SKIP_BLOCKED_SYMBOL')
            rr=bridge.receive_once(lambda:wire(peer.route,T+3*60000,True))
            check(f'{width}-{i}-peerafterhold',rr['status']=='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER' and rr['witness_persisted'])
            held+=1;peer_after_hold+=1
            # SQLite authoritative count/witness, not number of adapter responses.
            for l in lanes:
                v=J.status(l.writer.path,source=l.route.source)
                expected=4 if l is peer else 3
                check(f'{width}-{i}-{l.route.stream}-durable',v['sqlite_integrity_pass']
                      and v['closed_unique_records']==expected and v['persisted_commit_witnesses']==expected)
                rows+=v['persisted_commit_witnesses']
            final=sum(l.writer.path.stat().st_size for l in lanes)
            sizes.append({'initial_bytes':initial,'final_bytes':final})
    check(f'{width}-conservation',rows==3*width+2)
    return {'width_total_synthetic':width,'shards':len(plans),'max_shard_lanes':max(len(xs) for _,xs in plans),
       'open_frames':opens,'closed_frames_witnessed':rows,'known_local_holds':held,'peers_after_hold':peer_after_hold,
       'max_round_s':round(max(rounds),6),'sum_round_s':round(sum(rounds),6),'wall_s':round(time.perf_counter()-runtime0,6),
       'initial_file_bytes':sum(s['initial_bytes'] for s in sizes),'final_file_bytes':sum(s['final_bytes'] for s in sizes),
       'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}

if __name__=='__main__':
    os.umask(0o077)
    # Physical Windows D drive capacity from WSL mounted D. ext4 virtual
    # availability is informative only and cannot authorize physical growth.
    d=shutil.disk_usage('/mnt/d')
    check('D_reserve',d.free>RESERVE+64*1024**2)
    start=time.perf_counter();stage=15; measurements=[]
    while stage<=BATCH_LIMIT and time.perf_counter()-start<TOTAL_TEST_TIME_S:
        val=bench(stage*2 if stage==15 else stage) if stage==15 else bench(stage)
        measurements.append(val)
        if val['max_round_s']>BURST_STOP_S or shutil.disk_usage('/mnt/d').free<=RESERVE:break
        stage=60 if stage==15 else stage*2
    check('real_D_reserve_retained',shutil.disk_usage('/mnt/d').free>RESERVE)
    result={'status':'PASS_SCOPED_SYNTHETIC_NATIVE_PROFILE_ONLY','pins':PINS,'actual_network_requests':0,
            'actual_market_data_reads':0,'real_orders':0,'deployment':False,
            'sqlite':sqlite3.sqlite_version,'measurements':measurements,'checks':len(CHECKS),
            'hard_fixture_total_lane_limit':BATCH_LIMIT,'fixture_burst_guard_s':BURST_STOP_S,
            'physical_D_free_before_bytes':d.free,'physical_D_free_after_bytes':shutil.disk_usage('/mnt/d').free,
            'elapsed_s':round(time.perf_counter()-start,6),
            'live_capacity':'UNKNOWN','safe_expansion_requires':'fresh retained source plan + persistent lane isolation + actual bounded network/receive/time/durability/physical-disk run; no autoactivation'}
    with open(ROOT/'technical.json','x') as f:
        json.dump(result,f,indent=2,sort_keys=True);f.flush();os.fsync(f.fileno())
    print(json.dumps(result,sort_keys=True))
