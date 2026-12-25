import datetime as dt,hashlib,json,sqlite3,subprocess,sys,tempfile
from decimal import Decimal
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import store
from projection import POLICY
C={}
def check(k,b):
 if not b:raise AssertionError(k)
 C[k]=True
def run(p,policy=POLICY):
 r=subprocess.run([sys.executable,'-I','-B',str(Path(__file__).parent/'native.py'),'observe',str(p),policy],capture_output=True)
 try:j=json.loads(r.stdout.splitlines()[-1])
 except Exception:raise AssertionError(str(r.stdout)+str(r.stderr))
 return r.returncode,j
def build(db,ids):
 store.init(db)
 for id in ids:store.ingest_fixed(db,id)
def reject(k,db,policy=POLICY):
 code,j=run(db,policy);check(k,code==2 and j['status']=='HOLD' and 'callbacks' not in j)
with tempfile.TemporaryDirectory() as tmp:
 d=Path(tmp);d.chmod(0o700);a=d/'a.db';b=d/'b.db';c=d/'c.db'
 ids=list(store.n.FIXTURES);build(a,ids);build(b,ids[::-1]);build(c,ids[:1])
 code,x=run(a);code2,y=run(b)
 if code or code2:raise AssertionError(str(x)+str(y))
 check('fresh_native_processes',code==code2==0);check('reverse_store_order_identical',x==y)
 t0=dt.datetime(2024,12,31,23,58,tzinfo=dt.timezone.utc);epoch=dt.datetime(1970,1,1,tzinfo=dt.timezone.utc)
 times=[((t0+dt.timedelta(minutes=i+1)-epoch)//dt.timedelta(microseconds=1))*1000 for i in range(4)]
 check('independent_clock_oracle',[v[1:4] for v in x['callbacks']]==[[t,t,t] for t in times]);check('seam_exact',times[1]==1735689600000000000)
 check('independent_ohlcv_oracle',all([Decimal(s) for s in v[4:]]==[Decimal(s) for s in ['10','12','9','11','3']] for v in x['callbacks']))
 check('four_not_eight',x['callback_count']==4 and x['source_observations']==8);check('zero_execution',x['orders']==x['positions']==x['fill_callbacks']==0 and not x['trade_execution'] and not x['bar_execution'])
 check('wallet_unchanged',Decimal(x['wallet_usdt'])==10000 and Decimal(x['wallet_btc'])==0)
 check('eligibility_never_inferred',x['historical_available_us']==[None]*4 and x['strategy_eligible']==[False]*4)
 reject('policy_rejected',a,'historical');reject('partial_store_rejected',c)
 db=sqlite3.connect(a);db.execute('delete from observations where fixture=? and ordinal=0',('REST_MICROS',));db.commit();db.close();reject('observation_tampering_rejected',a)
 print(json.dumps({'checks':C,'count':len(C),'result':x,'native_sha256':hashlib.sha256((Path(__file__).parent/'native.py').read_bytes()).hexdigest(),'runtime':sys.version.split()[0],'dependency_lock_sha256':'a6e74e29538e0954ddefcd303b3db33201c686df9751adedc517ea56f6dda3da'},sort_keys=True))
