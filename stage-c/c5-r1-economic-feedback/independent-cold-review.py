"""Independent C5-R1 actual readback. Args: new run root, main stdout, main stderr.
No lifecycle, candidate imports, DB writes or external data. All rows artificial.
"""
import pathlib,sqlite3,sys,json,hashlib,collections
from fractions import Fraction
SC='STAGE_C_FIXED_ARTIFICIAL_POOL_ATTRIBUTION_ONLY'
APP=0x44464341
UNITS={'COUPON':3,'PAPER':2,'STAMP':4}
ACCTS=('origin','wallet','storage','fee-sink')
POST=(
 (('origin','PAPER',-1000),('wallet','PAPER',1000),('origin','COUPON',-6),('storage','COUPON',6)),
 (('storage','COUPON',-2),('wallet','COUPON',2),('wallet','PAPER',-51),('storage','PAPER',50),('fee-sink','PAPER',1)),
 (('storage','COUPON',-1),('wallet','COUPON',1),('wallet','PAPER',-26),('storage','PAPER',25),('fee-sink','PAPER',1)),
 (('wallet','PAPER',-2),('fee-sink','PAPER',2)),
)
FACT=(
 ('opening','POOL',None,0,0,'L01','FIXED_LOCAL_ARTIFICIAL','OPENING_LINKED'),
 ('reserve','STRATEGY','A:v1',3,0,None,'FIXED_LOCAL_ARTIFICIAL','FIXED_V1_RESERVE'),
 ('partial','STRATEGY','A:v1',2,1,'L02','FIXED_CONFIRMED_ARTIFICIAL','CONFIRMED_V1_PARTIAL'),
 ('activate','STRATEGY','A:v2',0,0,None,'FIXED_LOCAL_ARTIFICIAL','VERSION_ACTIVATION_NO_ECONOMIC_EFFECT'),
 ('reserve','STRATEGY','A:v2',2,0,None,'FIXED_LOCAL_ARTIFICIAL','FIXED_V2_RESERVE'),
 ('external_confirmed','OWNER_EXTERNAL',None,1,1,'L03','FIXED_CONFIRMED_ARTIFICIAL','CONFIRMED_OWNER_EXTERNAL_LINKED'),
 ('risk_probe','STRATEGY','A:v2',1,0,None,'FIXED_LOCAL_ARTIFICIAL','REFUSED_ACCOUNT_AGGREGATE_RISK'),
 ('external_unknown','UNKNOWN_ATTRIBUTION',None,None,None,None,'FIXED_UNCONFIRMED_ARTIFICIAL','UNCONFIRMED_EXTERNAL_HOLD'),
 ('fee_confirmed','UNKNOWN_ATTRIBUTION',None,0,2,'L04','FIXED_CONFIRMED_ARTIFICIAL','CONFIRMED_UNATTRIBUTED_FEE_LINKED'),
)

USC='STAGE_C_FIXED_ARTIFICIAL_UNKNOWN_EXACT_EFFECT_ONLY'
UFACT=(('opening',0,0,None,'L01','FIXED_LOCAL_ARTIFICIAL','OPENING_LINKED',0,'OPENING'),
 ('unknown_intent',3,0,None,None,'FIXED_ACK_ABSENT','UNKNOWN_INTENT_RECORDED',78,'UNKNOWN'),
 ('unknown_cancel',0,0,'Q02',None,'FIXED_CANCEL_ACK_ABSENT','CANCEL_ACK_UNKNOWN',78,'UNKNOWN_CANCEL'),
 ('risk_probe',1,0,'Q02',None,'FIXED_LOCAL_ARTIFICIAL','REFUSED_NEW_RISK_UNKNOWN',78,'UNKNOWN_CANCEL'),
 ('confirmed_partial',2,1,'Q02','L02','FIXED_CONFIRMED_ARTIFICIAL_FACT','CONFIRMED_LATE_PARTIAL_LINKED',26,'PARTIAL_UNKNOWN_REMAINDER'),
 ('risk_probe',1,0,'Q02',None,'FIXED_LOCAL_ARTIFICIAL','REFUSED_NEW_RISK_UNKNOWN',26,'PARTIAL_UNKNOWN_REMAINDER'),
 ('confirmed_cancel',1,0,'Q02',None,'FIXED_CONFIRMED_ARTIFICIAL_FACT','CONFIRMED_CANCEL_NO_EFFECT',0,'CONFIRMED_CANCELLED_REMAINDER'))
SPECS={'pool-final':('pool.sqlite',9,APP,SC,'de03da5cc636b913703f2e93f879c4ebe8953e0be9185f7d6642fa42907fe0a9'),
 'unknown-waiting':('unknown-waiting.sqlite',4,0x44464355,USC,'a46083ac981b4d345e096c583a4b62053e414841f2f81f452e868403da796d60'),
 'unknown-postcommit':('unknown-postcommit.sqlite',5,0x44464355,USC,'a6356cb212f838578ad30fee3ad9b4865f469babc22fd0d0428f070b16add983'),
 'unknown-final':('unknown.sqlite',7,0x44464355,USC,'a9492038d438fce0065fbbb37c90cf1ce845081a3ca1927366138477268e39b3')}
def main(args):
    root=pathlib.Path(args[0]);checks=0
    def ck(x):
        nonlocal checks
        assert x;checks+=1
    def sha(b):return hashlib.sha256(b).hexdigest()
    def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode('ascii')
    def h(x):return sha(canon(x))
    def read(path,pin=None):
        ck(path.is_file() and not path.is_symlink());b=path.read_bytes()
        if pin:ck(sha(b)==pin)
        return b
    ab=read(root/'actual.json');actual=json.loads(ab)
    ck(read(pathlib.Path(args[1]))==ab);ck(read(pathlib.Path(args[2]))==b'')
    ck(actual['status']=='PASS_SCOPED_C5_R1_MOCK_ONLY' and actual['check_count']==73 and len(actual['checks'])==73 and len(actual['calls'])==47)
    ck(actual['separate_partitions'] and not actual['combined_account'] and actual['actual_execution_feedback']=='NOT_RUN' and actual['real_orders']==0 and actual['real_funds'] is False and actual['external_dispatches']==0 and actual['esa_granted'] is False)
    for i,record in enumerate(actual['calls']):
        j=read(root/f'call-{i:03}.json');ck(json.loads(j)==record and canon(record)+b'\n'==j)
        stdout=read(root/f'call-{i:03}.stdout');stderr=read(root/f'call-{i:03}.stderr')
        ck(sha(stdout)==record['stdout_sha256'] and len(stdout)==record['stdout_bytes'])
        ck(sha(stderr)==record['stderr_sha256'] and len(stderr)==record['stderr_bytes']==0)
        ck((json.loads(stdout) if stdout else None)==record['result'])
        ck(record['started_utc']<=record['finished_utc'])
    by={x['label']:x for x in actual['calls']}
    # Labels are author-fixed harness calls; no process replay.
    fault=[x for x in actual['calls'] if x['exit']==71];ck(len(fault)==1 and 'late-partial' in fault[0]['label'] and fault[0]['stdout_bytes']==0)
    ck(sum(x['exit']==2 for x in actual['calls'])==7)
    lines=[x['result'] for x in actual['calls'] if x['result'] and x['result'].get('status')=='REPLAY_NO_NEW_EFFECT'];ck(len(lines)==2)
    ck(sum(x['result'] is not None and x['result'].get('status')=='RESEARCH_ONLY_CONSUMED' for x in actual['calls'])==4)
    ck(sum(x['result'] is not None and x['result'].get('status')=='REPLAY_NO_NEW_RESEARCH_RECEIPT' for x in actual['calls'])==4)
    def snapshot(path,label):
        fname,n,app,sc,pin=SPECS[label];pool=app==APP
        def closed():return path.is_file() and not path.is_symlink() and not any(pathlib.Path(str(path)+s).exists() for s in ('-wal','-shm','-journal'))
        ck(closed());ck(sha(read(path))==pin)
        db=sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True)
        try:
            db.execute('PRAGMA query_only=ON');db.execute('BEGIN')
            ck(db.execute('PRAGMA application_id').fetchone()==(app,));ck(db.execute('PRAGMA user_version').fetchone()==(1,))
            ck(db.execute('PRAGMA integrity_check').fetchall()==[('ok',)] and not db.execute('PRAGMA foreign_key_check').fetchall())
            source=db.execute('SELECT seq,source_id,payload,payload_sha256,receipt,linked_event FROM source_facts ORDER BY seq').fetchall()
            events=db.execute('SELECT seq,event_id,payload,payload_sha256,receipt,reverse_of FROM events ORDER BY seq').fetchall()
            rules=FACT if pool else UFACT
            ck(len(source)==n)
            m={};balances={(a,u):0 for a in ACCTS for u in UNITS};event_out=[];fact_out=[];posts=[]
            for i,(seq,eid,raw,digest,rec,rev) in enumerate(events,1):
                ck(seq==i and eid==f'L{i:02d}' and rev is None)
                v=json.loads(raw);ck(canon(v)==raw.encode() and h(v)==digest)
                ck(set(v)=={'id','kind','reverse_of','postings'} and v['id']==eid and v['reverse_of'] is None and v['kind']==('opening' if i==1 else 'allocation'))
                p=[]
                for line in v['postings']:
                    a,u,side=line['account'],line['unit'],line['side'];ck(a in ACCTS and u in UNITS and side in ('credit','debit'))
                    q=Fraction(line['amount'])*10**UNITS[u];ck(q.denominator==1 and q>0)
                    p.append((a,u,int(q)*(1 if side=='credit' else -1)))
                ck(tuple(p)==POST[i-1])
                stored=db.execute('SELECT ordinal,mock_account,unit,delta FROM postings WHERE event_id=? ORDER BY ordinal',(eid,)).fetchall()
                ck(stored==[(j,*v) for j,v in enumerate(p)]);posts.extend([eid,*v] for v in stored)
                ck(all(sum(d for a,u,d in p if u==k)==0 for k in UNITS))
                for a,u,vv in p:balances[a,u]+=vv
                rr=json.loads(rec);ck(canon(rr)==rec.encode() and rr=={'scope':sc,'event_id':eid,'status':'ARTIFICIAL_LEDGER_APPENDED','reverses':None,'posting_count':len(p),'external_dispatches':0,'real_orders':0,'real_funds':False})
                m[eid]=digest;event_out.append({'seq':seq,'event_id':eid,'payload':v,'payload_sha256':digest,'receipt':rr})
            ck(db.execute('SELECT count(*) FROM postings').fetchone()==(len(posts),))
            ck(dict(((a,u),v) for a,u,v in db.execute('SELECT mock_account,unit,amount FROM balances'))==balances)
            buckets={k:[0,0,0,0] for k in ('A:v1','A:v2','OWNER_EXTERNAL','UNKNOWN_ATTRIBUTION')};version=None;unknown=False;phase='EMPTY';rem=0
            for i,(seq,sid,raw,digest,rec,link) in enumerate(source,1):
                if pool:
                    kind,actor,ver,q,fee,target,evidence,status=rules[i-1];key=ver if actor=='STRATEGY' else actor
                    expected={'id':sid,'kind':kind,'account':'FIXED_ARTIFICIAL_ACCOUNT','pool':'FIXED_ARTIFICIAL_POOL','actor':actor,'strategy_version':ver,'q':q,'fee':fee,'evidence':evidence,'target_event':target,'target_sha256':m.get(target)}
                    if kind=='opening':version='A:v1'
                    elif kind=='activate':version=ver
                    elif kind=='reserve':ck(ver==version);buckets[key][1]+=q
                    elif kind in ('partial','external_confirmed'):
                        buckets[key][0]+=q;buckets[key][2]+=q*25;buckets[key][3]+=fee
                        if kind=='partial':buckets[key][1]-=q
                    elif kind=='external_unknown':unknown=True;ck(q is None and fee is None)
                    elif kind=='fee_confirmed':buckets[key][3]+=fee
                    elif kind=='risk_probe':
                        ck((buckets[key][0]+buckets[key][1]+q)*25<=150)
                        ck((sum(v[0]+v[1] for v in buckets.values())+q)*25>150)
                    extra={'local_numeric':'ACCEPTED_MOCK','account_numeric':'REFUSED_FIXTURE_EXPOSURE'} if kind=='risk_probe' else {}
                else:
                    kind,q,fee,intent,target,evidence,status,wanted_reserve,wanted_phase=rules[i-1]
                    expected={'id':sid,'kind':kind,'quantity':q,'fee':fee,'intent_id':intent,'evidence':evidence,'target_event':target,'target_sha256':m.get(target)}
                    if kind=='opening':phase='OPENING'
                    elif kind=='unknown_intent':rem=q;phase='UNKNOWN'
                    elif kind=='unknown_cancel':phase='UNKNOWN_CANCEL'
                    elif kind=='confirmed_partial':rem-=q;phase='PARTIAL_UNKNOWN_REMAINDER'
                    elif kind=='confirmed_cancel':ck(rem==q);rem=0;phase='CONFIRMED_CANCELLED_REMAINDER'
                    ck(rem*26==wanted_reserve and phase==wanted_phase)
                    extra={'reserve_paper_ticks':rem*26,'phase':phase}
                    if kind=='risk_probe':extra['numeric_capacity']='ACCEPTED_MOCK'
                ck(seq==i and sid==('A' if pool else 'Q')+f'{i:02d}' and link==target)
                v=json.loads(raw);ck(canon(v)==raw.encode() and h(v)==digest and v==expected)
                rr=json.loads(rec);ck(canon(rr)==rec.encode() and rr=={'scope':sc,'event_id':sid,'status':status,'linked_event':target,'real_orders':0,'real_funds':False,'external_dispatches':0,**extra})
                fact_out.append({'seq':seq,'source_id':sid,'payload':v,'payload_sha256':digest,'receipt':rr,'linked_event':link})
            ck(len({r[-1] for r in source if r[-1] is not None})==len(events))
            ck({r[-1] for r in source if r[-1] is not None}==set(m))
            ck(all(sum(v for (a,u),v in balances.items() if u==unit)==0 for unit in UNITS))
            cash=balances['wallet','PAPER'];holding=balances['wallet','COUPON'];fee=balances['fee-sink','PAPER']
            if pool:
                reserve=sum(x[1] for x in buckets.values())*26;rem=sum(x[1] for x in buckets.values());principal=sum(x[2] for x in buckets.values())
                ck(cash==1000-principal-fee and holding==sum(x[0] for x in buckets.values()) and fee==sum(x[3] for x in buckets.values()))
                responsibility={k:dict(zip(('holding','remaining','principal','fee'),v),reserve=v[1]*26) for k,v in buckets.items()}
                ck((cash,holding,fee,reserve,rem,version,unknown)==(921,3,4,78,3,'A:v2',True))
            else:
                reserve=rem*26;unknown=phase in ('UNKNOWN','UNKNOWN_CANCEL','PARTIAL_UNKNOWN_REMAINDER')
                ck(cash==1000-holding*25-fee);responsibility=None
            ck(reserve<=cash)
            state={'cash':cash,'holding':holding,'fee':fee,'reserve':reserve,'remaining':rem,'unknown':unknown,'facts':len(source),'events':len(events),'postings':len(posts),'phase':phase if not pool else 'HOLD_EXTERNAL_UNKNOWN'}
            db.rollback()
        finally:db.close()
        ck(closed() and sha(read(path))==pin)
        return (state,fact_out,event_out,posts,[[a,u,v] for (a,u),v in sorted(balances.items()) if v],responsibility)
    states={}
    expected_receipts=set()
    for label,(name,n,app,sc,pin) in SPECS.items():
        ck(actual['source_db_sha256'][label]==pin)
        primary=snapshot(root/name,label);restored=snapshot(root/'recovery'/(label+'.sqlite'),label)
        ck(primary==restored)
        state,facts,events,posts,balances,resp=primary;states[label]=state
        envelopes=[]
        for suffix in ('','-restored'):
            filename=label+suffix+'.json';raw=read(root/'feedback'/filename,actual['feedback_sha256'][filename]);env=json.loads(raw);ck(canon(env)+b'\n'==raw)
            ck(env['source_fact_time']=='UNKNOWN' and env['observer_state']=='CLOSED_LOCAL_READ_COMPLETED')
            b=env['evidence'];ck(h(b)==env['evidence_sha256'])
            ck(b['source_db_sha256']==pin and b['snapshot']==label and b['revision']==n and b['profile_app']==app and b['profile_scope']==sc)
            ck(b['source_facts']==facts and b['events']==events and b['postings']==posts and b['balances']==balances)
            ck(b['qualification_reference']=='NONE_MOCK_ONLY')
            s=b['scope'];ck(s['source_scope']=='MOCK_NO_FUNDS' and s['qualification']=='NOT_EVALUATED' and s['actual_execution_feedback']=='NOT_RUN' and s['source_fact_time']=='UNKNOWN' and s['source_currentness']=='UNKNOWN')
            for k in ('esa_granted','task_admission','registry_admission','real_execution_authorized','actual_market','real_funds'):ck(s[k] is False)
            for k in ('actual_fees','actual_fill_quantity','actual_cost_comparison'):ck(s[k] is None)
            ck(s['real_orders']==s['external_dispatches']==0)
            summary=b['summary'];ck(summary['cash']==state['cash'] and summary['holding']==state['holding'] and summary['source_facts']==state['facts'] and summary['ledger_events']==state['events'] and summary['posting_rows']==state['postings'])
            if app==APP:
                ck(summary['responsibility']==resp and summary['pool_reserve']==state['reserve'] and summary['new_risk_authorized'] is False and summary['external_unknown'] is True)
            else:ck(summary['reserve']==state['reserve'] and summary['remaining']==state['remaining'] and summary['phase']==state['phase'] and summary['unknown']==state['unknown'] and summary['historical_unknown_facts']==2)
            envelopes.append(env)
        ck(envelopes[0]['evidence']==envelopes[1]['evidence'] and envelopes[0]['evidence_sha256']==envelopes[1]['evidence_sha256'])
        b=envelopes[0]['evidence'];key=h([b['run_id'],b['partition'],label,n]);name=key+'.json';expected_receipts.add(name)
        rr=read(root/'research-receipts'/name,actual['research_receipt_sha256'][name]);r=json.loads(rr);ck(canon(r)+b'\n'==rr)
        ck(r['source_db_sha256']==pin and r['evidence_sha256']==envelopes[0]['evidence_sha256'] and r['research_only'] is True and r['qualification']=='NOT_EVALUATED')
        for k in ('esa_granted','registry_admission','task_admission','real_execution_authorized'):ck(r[k] is False)
        ck(r['real_orders']==0 and r['derived']['scientific_inference']=='NOT_EVALUATED' and r['derived']['actual_cost_comparison'] is None)
        d=r['derived'];ck(d['research_evidence_id']==key and d['snapshot']==label and d['source_facts']==state['facts'] and d['confirmed_artificial_ledger_events']==state['events'] and d['exact_postings']==state['postings'])
        ck(d['known_artificial_fee_paper_ticks']==state['fee'] and d['known_artificial_remaining_coupon_ticks']==state['remaining'] and d['known_artificial_reserve_paper_ticks']==state['reserve'] and d['unresolved']==state['unknown'] and d['risk_authorized'] is False and d['source_fact_time']=='UNKNOWN')
    ck({p.name for p in (root/'research-receipts').iterdir()}==expected_receipts==set(actual['research_receipt_sha256']))
    for l,r in (('reject_wrong_source','FEEDBACK_IDENTITY'),('reject_wrong_feedback_pin','FEEDBACK_FILE_PIN'),('reject_wrong_db_pin','SNAPSHOT_PIN'),('reject_conflicting_body','FEEDBACK_IDENTITY_CONFLICT'),('reject_real_scope_claim','FEEDBACK_SCOPE')):
        ck(by[l]['exit']==2 and by[l]['result']['reason']==r)
    for label,(name,n,app,scope,pin) in SPECS.items():
        ck(sha(read(root/name))==pin==sha(read(root/'recovery'/(label+'.sqlite'))))
    print(json.dumps({'status':'PASS_SCOPED_C5_R1_INDEPENDENT_READONLY','checks':checks,'author_calls':47,'author_assertions':73,'verified_db_files':8,'verified_feedback_envelopes':8,'verified_research_receipts':4,'actual_sha256':sha(ab),'states':states,'fault_exit':71,'fixture_replay_no_effect':2,'research_replay_no_effect':4,'real_orders':0,'real_funds':False,'actual_execution_feedback':'NOT_RUN','source_db_unchanged':True,'no_lifecycle_rerun':True},sort_keys=True))
if __name__=='__main__':
    try:main(sys.argv[1:])
    except Exception as e:
        print(json.dumps({'status':'HOLD_INDEPENDENT','exception_type':type(e).__name__,'line':__import__('traceback').extract_tb(e.__traceback__)[-1].lineno}));sys.exit(2)
