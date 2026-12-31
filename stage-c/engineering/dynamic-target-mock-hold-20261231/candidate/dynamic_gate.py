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
def control(root):
    p=root/'paused.json'
    if p.exists():need(same(read(p),{'mode':'SYNTHETIC','paused':True}),'CONTROL_HOLD');return False
    return True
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
def profile(root):
    entries=[OPEN,OPEN2];postings=list(START_POST);balances=[{}];bal={}
    def add(ds):
        for a,u,d in ds:bal[(a,u)]=bal.get((a,u),0)+d
        need(all(v>=0 for (a,u),v in bal.items() if a!='origin'),'MOCK_SOURCE_BALANCE_HOLD')
        balances.append({k:v for k,v in bal.items() if v})
    for ds in postings:add(ds)
    intents=[];pending=None
    for p in sorted(root.glob('intent-*.json')):
        i=read(p);t=target(i['target']);n=len(intents)+1
        need(p.name==f'intent-{n:02}.json' and t['tick']==n and pending is None,'INTENT_SEQUENCE_HOLD')
        need(same(i,intent(t,bal.get(('wallet','COUPON'),0),bal.get(('wallet','PAPER'),0))),'INTENT_RECONCILE_HOLD')
        intents.append(i);rpath=root/f'report-{n:02}.json'
        if i['delta']==0:need(not rpath.exists(),'NO_OP_REPORT_HOLD')
        elif rpath.exists():
            r=report(i,read(rpath));entry,ds=post(i,r,f'L{len(entries)+1:02}')
            entries.append(entry);postings.append(ds);add(ds)
        else:pending=i
    need(len(list(root.glob('report-*.json')))==len(entries)-2,'ORPHAN_REPORT_HOLD')
    profile=L.FixedProfile(APP,SCOPE,tuple(entries),{e['id']:(k,e) for k,e in enumerate(entries,1)},tuple(postings),tuple(balances),tuple(None for _ in entries))
    return profile,intents,pending
def reconcile(root,apply=False,crash=False):
    p,ii,pending=profile(root)
    with transaction(root/'mock.sqlite',APP,'rw' if apply else 'ro') as db:
        rows,b=L._audit(db,p)
        if apply:
            for e in p.fixed[len(rows):]:L._apply_in_transaction(db,e['id'],profile=p)
            rows,b=L._audit(db,p)
        result={'status':'HOLD_REPORT_UNAPPLIED' if len(rows)!=len(p.fixed) else 'HOLD_OUTSTANDING_REPORT' if pending else 'RECONCILED_SYNTHETIC_ONLY',
                'decisions':len(ii),'ledger_events':len(rows),'cash':b['wallet','PAPER'],'holding':b['wallet','COUPON'],
                'fees':b['fee-sink','PAPER'],'pending':pending['intent_id'] if pending else None,'real_orders':0,'external_dispatches':0}
    if crash:os._exit(71)
    return result
def run(root,action,obj,crash):
    need(root.parent.resolve()==ROOT and root.name.startswith('case-') and not root.is_symlink(),'ROOT_HOLD')
    if action=='init':
        root.mkdir(mode=0o700);L._init_storage(root/'mock.sqlite',APP);return reconcile(root,True)
    fd=os.open(root/'writer.lock',os.O_CREAT|os.O_WRONLY|os.O_NOFOLLOW,0o600)
    try:
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        s=reconcile(root);p,ii,pending=profile(root)
        if action=='inspect':return s
        if action=='pause':
            if control(root):write(root/'paused.json',{'mode':'SYNTHETIC','paused':True})
            return {'status':'PAUSED_NEW_ADMISSION_ONLY','real_orders':0}
        if action=='recover':return reconcile(root,True)
        if action=='target':
            t=target(obj);n=t['tick']
            if n<=len(ii):
                need(same(t,ii[n-1]['target']),'DECISION_CONFLICT')
                return {'status':'REPLAY_IDENTICAL_NO_NEW_EFFECT','intent_id':ii[n-1]['intent_id'],'real_orders':0}
            need(control(root) and s['status']=='RECONCILED_SYNTHETIC_ONLY' and n==len(ii)+1,'ADMISSION_HOLD')
            i=intent(t,s['holding'],s['cash']);write(root/f'intent-{n:02}.json',i)
            return {'status':'NO_OP' if i['delta']==0 else 'AWAITING_SYNTHETIC_REPORT','intent_id':i['intent_id'],'delta':i['delta'],'real_orders':0}
        if action=='report':
            need(type(obj)is dict,'REPORT_HOLD')
            # Independent source replay keyed by exact intent and report identity, never reorders.
            matches=[i for i in ii if i['intent_id']==obj.get('intent_id')]
            need(len(matches)==1,'REPORT_IDENTITY_HOLD');i=matches[0];r=report(i,obj);rp=root/f"report-{i['target']['tick']:02}.json"
            if rp.exists():need(same(read(rp),r),'REPORT_CONFLICT')
            else:need(pending is not None and same(i,pending) and s['status']=='HOLD_OUTSTANDING_REPORT','REPORT_PHASE_HOLD');write(rp,r)
            return reconcile(root,True,crash)
        raise ContractError('ACTION_HOLD')
    finally:os.close(fd)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('action',choices=('init','inspect','target','report','pause','recover'));p.add_argument('--json');p.add_argument('--fault-after-commit',action='store_true');a=p.parse_args()
    try:
        need(not a.fault_after_commit or a.action=='report','FAULT_SCOPE_HOLD')
        print(canonical(run(a.root,a.action,json.loads(a.json) if a.json else None,a.fault_after_commit)))
    except (ContractError,ValueError,TypeError,OSError,KeyError):print('{"status":"HOLD","real_orders":0}');raise SystemExit(2)

