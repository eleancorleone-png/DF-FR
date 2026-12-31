"""Local synthetic target/receipt adapter; *no matcher*, no external dispatch.
Reuses exact integer/Decimal Stage C ledger; synthetic qualification is never ESA.
"""
import argparse, fcntl, json, os, sys
from pathlib import Path
from df_fr_c import ledger_mock as L
from df_fr_c.mock_contract import DYNAMIC_APP as APP,DYNAMIC_SCOPE as SCOPE,canonical,sha,need,unit,transaction,risk_decision,coupon_cost,ContractError
ROOT=Path(__file__).resolve().parent
Q={'strategy':'SYNTHETIC_TEST_ALPHA','version':1,'account':'SYNTHETIC_ACCOUNT','source':'SYNTHETIC_TEST_SOURCE','scope':'SIMULATED_QUALIFICATION_ONLY','max_target_ticks':6,'real_execution_authorized':False}
Q2={**Q,'strategy':'SYNTHETIC_TEST_BETA','version':2,'max_target_ticks':4}
AUTH={x['strategy']:x for x in (Q,Q2)}
OPEN=L.entry('L01','opening',[L.line('origin','PAPER','debit','10.00'),L.line('wallet','PAPER','credit','10.00'),L.line('origin','COUPON','debit','0.020'),L.line('storage','COUPON','credit','0.020')])
# Opening storage PAPER required to simulate SELL settlement. Separate opening economic event (fixed mock counterparty).
OPEN2=L.entry('L02','opening',[L.line('origin','PAPER','debit','10.00'),L.line('storage','PAPER','credit','10.00')])
START_POST=((('origin','PAPER',-1000),('wallet','PAPER',1000),('origin','COUPON',-20),('storage','COUPON',20)),(('origin','PAPER',-1000),('storage','PAPER',1000)))
def fields(o,keys):
    need(type(o)is dict and set(o)==set(keys.split()),'FIELDS_HOLD')
def write(p,o):
    fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'w') as f:f.write(canonical(o)+'\n');f.flush();os.fsync(f.fileno())
    fd=os.open(p.parent,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)
def read(p):
    need(p.is_file() and not p.is_symlink(),'SOURCE_HOLD')
    return json.loads(p.read_text())
def same(x,y):return canonical(x)==canonical(y)
def target(o):
    fields(o,'scope strategy version account source qualification_sha tick target_ticks')
    need(o['scope']=='SYNTHETIC_TARGET_ONLY' and type(o['strategy'])is str and o['strategy'] in AUTH,'QUALIFICATION_HOLD')
    q=AUTH[o['strategy']]
    need(type(o['version'])is int and o['version']==q['version'] and o['account']==q['account'] and o['source']==q['source'] and o['qualification_sha']==sha(q),'QUALIFICATION_HOLD')
    need(type(o['tick'])is int and 1<=o['tick']<=40 and type(o['target_ticks'])is int and 0<=o['target_ticks']<=q['max_target_ticks'],'TARGET_HOLD')
    return o
def intent(t,holding,cash):
    t=target(t);delta=t['target_ticks']-holding
    if delta>0:need(risk_decision(cash,holding,False,0,delta)=='ACCEPTED_MOCK','RISK_HOLD')
    if delta<0:need(-delta<=holding and cash>=0,'RISK_HOLD')
    return {'target':t,'intent_id':sha(t),'delta':delta,'mode':'SYNTHETIC','control':'UNPAUSED_AT_ADMISSION','real_orders':0}
def report(i,r):
    fields(r,'scope source report_id intent_id side qty_ticks price_paper_ticks fee_paper_ticks')
    need(r['scope']=='SYNTHETIC_CONFIRMED_FIXTURE_FACT' and r['source']=='SYNTHETIC_TEST_SOURCE' and r['report_id']=='R-'+str(i['target']['tick']) and r['intent_id']==i['intent_id'],'REPORT_IDENTITY_HOLD')
    d=i['delta'];need(d!=0 and r['side']==('BUY' if d>0 else 'SELL') and type(r['qty_ticks'])is int and r['qty_ticks']==abs(d),'REPORT_QUANTITY_HOLD')
    need(type(r['price_paper_ticks'])is int and r['price_paper_ticks']==25 and type(r['fee_paper_ticks'])is int and r['fee_paper_ticks']==1,'REPORT_UNIT_HOLD')
    return r
def money(n,scale):return f'{n//10**scale}.{n%10**scale:0{scale}d}'
def post(i,r,eid):
    d=i['delta'];q=abs(d);fee=r['fee_paper_ticks'];v=q*r['price_paper_ticks'];b=d>0
    # Independent expected cash/quantity signed entries, from injected mock report, not matching.
    ds=(('storage','COUPON',-d),('wallet','COUPON',d),('wallet','PAPER',-(v+fee) if b else v-fee),('storage','PAPER',v if b else -v),('fee-sink','PAPER',fee))
    rows=[L.line(a,u,'credit' if d0>0 else 'debit',money(abs(d0),L.SCALES[u])) for a,u,d0 in ds]
    return L.entry(eid,'allocation',rows),ds

from df_fr_c.mock_contract import event_row,check_integrity
EMPTY_HEAD=sha({'scope':SCOPE,'journal':'EMPTY'})
def chain(rows):
    h=EMPTY_HEAD
    for row in rows:h=sha([h,list(row)])
    return h
def source_row(seq,kind,data,link=None):
    sid=('I'+str(data['target']['tick']) if kind=='intent' else data['report_id'] if kind=='report' else 'P1')
    body={'id':sid,'kind':kind,'data':data}
    receipt={'scope':SCOPE,'event_id':sid,'status':'SYNTHETIC_SOURCE_COMMITTED','real_orders':0,'external_dispatches':0,'real_funds':False}
    return (*event_row(seq,body,receipt,APP),link)
def profile(rows):
    entries=[OPEN,OPEN2];postings=list(START_POST);balances=[{}];bal={}
    def add(ds):
        for a,u,d in ds:bal[(a,u)]=bal.get((a,u),0)+d
        need(all(v>=0 for (a,u),v in bal.items() if a!='origin'),'MOCK_SOURCE_BALANCE_HOLD')
        balances.append({k:v for k,v in bal.items() if v})
    for ds in postings:add(ds)
    intents=[];reports={};pending=None;paused=False
    for seq,row in enumerate(rows,1):
        body=json.loads(row[2]);fields(body,'id kind data');kind=body['kind'];data=body['data'];link=None
        if kind=='intent':
            t=target(data['target']);n=len(intents)+1
            need(not paused and pending is None and t['tick']==n,'INTENT_SEQUENCE_HOLD')
            need(same(data,intent(t,bal.get(('wallet','COUPON'),0),bal.get(('wallet','PAPER'),0))),'INTENT_RECONCILE_HOLD')
            intents.append(data)
            if data['delta']!=0:pending=data
        elif kind=='report':
            need(pending is not None,'REPORT_PHASE_HOLD')
            r=report(pending,data);entry,ds=post(pending,r,f'L{len(entries)+1:02}')
            entries.append(entry);postings.append(ds);add(ds);link=entry['id']
            reports[pending['intent_id']]=r;pending=None
        elif kind=='pause':
            need(not paused and same(data,{'mode':'SYNTHETIC','paused':True}),'CONTROL_RECONCILE_HOLD');paused=True
        else:raise ContractError('SOURCE_KIND_HOLD')
        need(tuple(row)==source_row(seq,kind,data,link),'SOURCE_EVIDENCE_HOLD')
    p=L.FixedProfile(APP,SCOPE,tuple(entries),{e['id']:(k,e) for k,e in enumerate(entries,1)},tuple(postings),tuple(balances),tuple(None for _ in entries))
    return p,intents,reports,pending,paused
def rows(db):
    return db.execute('SELECT seq,source_id,payload,payload_sha256,receipt,linked_event FROM source_facts ORDER BY seq').fetchall()
def state(db):
    ss=rows(db);head=chain(ss)
    need(db.execute('SELECT id,event_count,head FROM authority_checkpoint').fetchall()==[(1,len(ss),head)],'AUTHORITY_CHECKPOINT_HOLD')
    p,ii,rr,pending,paused=profile(ss)
    er,b=L._audit(db,p)
    need(len(er)==len(p.fixed),'ECONOMIC_SOURCE_PREFIX_HOLD')
    result={'status':'HOLD_OUTSTANDING_REPORT' if pending else 'RECONCILED_SYNTHETIC_ONLY','decisions':len(ii),'ledger_events':len(er),
            'cash':b['wallet','PAPER'],'holding':b['wallet','COUPON'],'fees':b['fee-sink','PAPER'],
            'pending':pending['intent_id'] if pending else None,'paused':paused,'real_orders':0,'external_dispatches':0}
    return ss,ii,rr,pending,paused,result
def append(db,ss,kind,data,link=None):
    new=source_row(len(ss)+1,kind,data,link);candidate=ss+[new]
    p,*_=profile(candidate)
    if link:need(L._apply_in_transaction(db,link,profile=p)=='ARTIFICIAL_LEDGER_APPENDED','LEDGER_APPEND_HOLD')
    db.execute('INSERT INTO source_facts VALUES(?,?,?,?,?,?)',new)
    changed=db.execute('UPDATE authority_checkpoint SET event_count=?,head=? WHERE id=1 AND event_count=? AND head=?',(len(candidate),chain(candidate),len(ss),chain(ss)))
    need(changed.rowcount==1,'AUTHORITY_WRITE_HOLD')
    return state(db)[-1]
def export(root,ii,rr,paused):
    # Explicit diagnostic only. Never read on admission or recovery. No overwrite.
    for i in ii:
        n=i['target']['tick'];p=root/f'intent-{n:02}.json'
        if not p.exists():write(p,i)
        if i['intent_id'] in rr:
            p=root/f'report-{n:02}.json'
            if not p.exists():write(p,rr[i['intent_id']])
    if paused and not (root/'paused.json').exists():write(root/'paused.json',{'mode':'SYNTHETIC','paused':True})
def run(root,action,obj,fault):
    need(root.parent.resolve()==ROOT and root.name.startswith('case-') and not root.is_symlink(),'ROOT_HOLD')
    database=root/'mock.sqlite'
    if action=='init':
        root.mkdir(mode=0o700);L._init_storage(database,APP)
        with transaction(database,APP,'rw') as db:
            db.execute('CREATE TABLE authority_checkpoint(id INTEGER PRIMARY KEY CHECK(id=1),event_count INTEGER NOT NULL,head TEXT NOT NULL)')
            db.execute('INSERT INTO authority_checkpoint VALUES(1,0,?)',(EMPTY_HEAD,))
            p,*_=profile([])
            for e in p.fixed:L._apply_in_transaction(db,e['id'],profile=p)
            return state(db)[-1]
    need(database.is_file() and not database.is_symlink(),'DB_SCOPE_HOLD')
    fd=os.open(root/'writer.lock',os.O_CREAT|os.O_WRONLY|os.O_NOFOLLOW,0o600)
    try:
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        with transaction(database,APP,'ro' if action in ('inspect','recover','export') else 'rw') as db:
            ss,ii,rr,pending,paused,s=state(db)
            if action in ('inspect','recover'):return s
            if action=='export':export(root,ii,rr,paused);return {'status':'DIAGNOSTIC_EXPORT_ONLY','real_orders':0}
            if action=='pause':
                if not paused:append(db,ss,'pause',{'mode':'SYNTHETIC','paused':True})
                result={'status':'PAUSED_NEW_ADMISSION_ONLY','real_orders':0}
            elif action=='target':
                t=target(obj);n=t['tick']
                if n<=len(ii):
                    need(same(t,ii[n-1]['target']),'DECISION_CONFLICT')
                    return {'status':'REPLAY_IDENTICAL_NO_NEW_EFFECT','intent_id':ii[n-1]['intent_id'],'real_orders':0}
                need(not paused and pending is None and n==len(ii)+1,'ADMISSION_HOLD')
                i=intent(t,s['holding'],s['cash']);append(db,ss,'intent',i)
                result={'status':'NO_OP' if not i['delta'] else 'AWAITING_SYNTHETIC_REPORT','intent_id':i['intent_id'],'delta':i['delta'],'real_orders':0}
            elif action=='report':
                need(type(obj)is dict,'REPORT_HOLD')
                matches=[i for i in ii if i['intent_id']==obj.get('intent_id')]
                need(len(matches)==1,'REPORT_IDENTITY_HOLD');i=matches[0];r=report(i,obj)
                if i['intent_id'] in rr:
                    need(same(rr[i['intent_id']],r),'REPORT_CONFLICT');return s
                need(pending is not None and same(i,pending),'REPORT_PHASE_HOLD')
                result=append(db,ss,'report',r,f'L{s["ledger_events"]+1:02}')
            else:raise ContractError('ACTION_HOLD')
            if fault=='precommit':os._exit(72)
        if fault=='postcommit':os._exit(71)
        return result
    finally:os.close(fd)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('action',choices=('init','inspect','target','report','pause','recover','export'));p.add_argument('--json');p.add_argument('--fault',choices=('none','precommit','postcommit'),default='none');a=p.parse_args()
    try:
        need(a.fault=='none' or a.action in ('target','report','pause'),'FAULT_SCOPE_HOLD')
        print(canonical(run(a.root,a.action,json.loads(a.json) if a.json else None,a.fault)))
    except (ContractError,ValueError,TypeError,OSError,KeyError):print('{"status":"HOLD","real_orders":0}');raise SystemExit(2)

