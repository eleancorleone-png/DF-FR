"""Fresh isolated processes and an independent datetime/Decimal oracle."""
import datetime as dt,hashlib,importlib.util,json,os,sqlite3,subprocess,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import projection as P
import store
C={}
def check(name,truth):
 if not truth:raise AssertionError(name)
 C[name]=True
def run(db,policy=P.POLICY):
 return subprocess.run([sys.executable,'-I','-B',str(Path(__file__).resolve().parent/'projection.py'),'project',str(db),policy],capture_output=True)
def reject(name,db,policy=P.POLICY):
 a=run(db,policy);check(name,a.returncode==2 and json.loads(a.stdout)=={'status':'HOLD','reason':'PROJECTION_BOUNDARY'})
def build(db,ids):
 store.init(db)
 for id in ids:store.ingest_fixed(db,id)
with tempfile.TemporaryDirectory() as tmp:
 d=Path(tmp);d.chmod(0o700);a=d/'a.db';b=d/'b.db';c=d/'c.db'
 ids=list(store.n.FIXTURES);build(a,ids);build(b,ids[::-1]);build(c,ids[:1])
 x=run(a);y=run(b);check('fresh_cli_success',x.returncode==y.returncode==0);check('insertion_order_independent',x.stdout==y.stdout)
 z=json.loads(x.stdout);events=z['canonical_events'];check('nonadditive',z['source_observations']==8 and len(events)==4 and len({v['synthetic_clock_ns'] for v in events})==4)
 base=dt.datetime(2024,12,31,23,58,tzinfo=dt.timezone.utc);epoch=dt.datetime(1970,1,1,tzinfo=dt.timezone.utc)
 t=[((base+dt.timedelta(minutes=i+1)-epoch)//dt.timedelta(microseconds=1))*1000 for i in range(4)]
 check('independent_time_oracle',[v['synthetic_clock_ns'] for v in events]==t);check('seam',t[1]==1735689600000000000)
 check('explicit_unknown_availability',all(v['historical_available_us'] is None and v['strategy_eligible'] is False for v in events))
 check('exact_ohlcv',all(v['ohlcv']==['10.00','12.00','9.00','11.00','3.000000'] for v in events))
 check('full_store_binding',z['source_logical_digest']==P.DIGEST)
 reject('wrong_policy',a,'historical');reject('partial_store',c)
 db=sqlite3.connect(a);db.execute('delete from observations where fixture=? and ordinal=0',('REST_MICROS',));db.commit();db.close();reject('missing_observation',a)
 db=sqlite3.connect(b);db.execute("update bars set canonical='{}' where open_us=(select min(open_us) from bars)");db.commit();db.close();reject('changed_bar',b)
 check('engine_dependency_observation',importlib.util.find_spec('nautilus_trader') is None)
 print(json.dumps({'status':'PASS_FIXED_SYNTHETIC_PROJECTION_ONLY_NATIVE_HOLD','checks':C,'count':len(C),'result':z,'projection_sha256':hashlib.sha256((Path(__file__).parent/'projection.py').read_bytes()).hexdigest(),'native_engine':'NOT_INSTALLED_IN_THIS_CLOUD_RUNTIME','native_callbacks':0,'formal_acceptance':'HOLD','market_requests':0},sort_keys=True))
