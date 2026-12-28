from pathlib import Path
from fractions import Fraction as F
from hashlib import sha256
import sqlite3,json,sys,math
root=Path(sys.argv[1]);p=root/'actual-run/tasks.sqlite'
h=lambda v:sha256(v).hexdigest()
canon=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
raw=lambda v:v if isinstance(v,bytes) else v.encode('utf8')
before=h(p.read_bytes()); db=sqlite3.connect(p.as_uri()+'?mode=ro',uri=True);db.row_factory=sqlite3.Row
tables={k:[dict(r) for r in db.execute('SELECT * FROM '+k)] for k in ('tasks','receipts','fixture_worker_claims','research_assets')}
db.close();after=h(p.read_bytes())
checks=[];maxerr=0.0
def ck(n,ok):
    if not ok:raise ValueError(n)
    checks.append(n)
def numeric(n,a,b):
    global maxerr
    ck(n,type(a) in (int,float) and math.isfinite(a) and abs(a-float(b))<1e-12)
    maxerr=max(maxerr,abs(a-float(b)))
ck('db_before_after',before==after)
ck('counts',[len(tables[k]) for k in tables]==[2,2,2,0])
protocol=json.loads((root/'protocol.json').read_bytes());fx=protocol['fixture'];fsha=h(canon(fx))
bytask={x['task_key']:x for x in tables['tasks']};claim={x['task_key']:x for x in tables['fixture_worker_claims']}
outputs=[]
for row in tables['receipts']:
    key=row['task_key']; task=bytask[key]; s=json.loads(task['payload']); r=json.loads(row['result']); name=s['run_id']
    ck('completed_'+name,task['state']=='COMPLETED' and claim[key]['generation']==1 and claim[key]['claim_state']=='COMMITTED')
    ck('raw_task_hash_'+name,h(raw(task['payload']))==task['spec_sha']==r['spec_sha256'])
    ck('raw_receipt_hash_'+name,h(raw(row['result']))==row['result_sha'])
    ck('inner_result_hash_'+name,h(canon(r['result']))==r['result_sha256'])
    ck('fixture_sha_'+name,s['fixture_sha256']==r['fixture_sha256']==fsha)
    ck('protocol_source_distinction_'+name,r['source_sha256']==r['protocol_sha256']==s['protocol_sha256'] and r['fixture_sha256']!=r['source_sha256'])
    ck('expression_sha_'+name,s['expression_sha256']==r['expression_sha256']==h(canon(s['expression'])))
    ck('safe_scope_'+name,r['real_execution_authorized'] is False and r['esa_granted'] is False and r['qualification']=='NOT_EVALUATED' and r['new_market_requests']==r['real_orders']==0 and r['result']['scientific_result'] is False and r['result']['real_orders']==0)
    target_profile=next(x for x in protocol['prelocked_profiles'] if x['run']==name)
    ck('prelocked_profile_'+name,[x['risk_weights'] for x in s['expression']['targets']]==target_profile['risk_weights'])
    prev=[F(0),F(0),F(1)];wealth=F(1);exact=[]
    for i,(t,rr,x) in enumerate(zip(s['expression']['targets'],fx['ticks'],r['result']['rows'])):
        name_i=name+'_'+str(i)
        ck('clock_'+name_i,t['known']==fx['known'][i]==x['known'] and t['month']==fx['months'][i]==x['month'] and t['known']<t['month'])
        risky=[F(k) for k in t['risk_weights']]; w=risky+[1-sum(risky)]
        ret=[F(k,10000) for k in rr];gross=sum(w[j]*ret[j] for j in range(3));turn=sum(abs(w[j]-prev[j]) for j in range(3))
        fee=turn/1000;net=(1-fee)*(1+gross)-1;drift=[w[j]*(1+ret[j])/(1+gross) for j in range(3)];wealth*=1+net
        for label,ex in [('target',w),('drift',drift)]:
            ck(label+'_len_'+name_i,len(x[label])==3)
            for j,v in enumerate(ex):numeric(label+'_'+name_i+'_'+str(j),x[label][j],v)
        for label,ex in [('gross',gross),('l1_including_cash',turn),('fee_rate',fee),('net',net),('wealth',wealth)]:numeric(label+'_'+name_i,x[label],ex)
        exact.append({'month':t['month'],'target':[str(v) for v in w],'gross':str(gross),'l1_including_cash':str(turn),'fee_rate':str(fee),'net':str(net),'drift':[str(v) for v in drift],'wealth':str(wealth)})
        prev=drift
    outputs.append({'run_id':name,'task_key':key,'result_sha256':r['result_sha256'],'exact':exact})
print(json.dumps({'status':'ROOT_INDEPENDENT_READONLY_ORACLE_PASS','checks':len(checks),'check_names':checks,'max_abs_err':maxerr,'db_sha256_before':before,'db_sha256_after':after,'counts':[len(tables[k]) for k in tables],'outputs':outputs,'new_worker_calls':0,'new_market_requests':0,'new_orders':0},sort_keys=True))
