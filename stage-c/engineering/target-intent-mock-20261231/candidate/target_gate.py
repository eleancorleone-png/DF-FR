"""Fixed artificial target-to-intent admission, using existing exact C5 kernel.
No venue adapter, credentials, external dispatch, or real execution.
"""
import argparse, fcntl, json, os, subprocess, sys
from pathlib import Path
from df_fr_c import unknown_effect as fx
from df_fr_c.mock_contract import canonical, sha, risk_decision, coupon_reserve, need, ContractError

TARGET={'schema':'synthetic-target-v1','strategy':'FIXTURE_ONLY','version':'1','account':'PAPER_ONLY','target_ticks':3}
CONTROL={'schema':'synthetic-control-v1','mode':'MOCK','strategy':'FIXTURE_ONLY','version':'1','account':'PAPER_ONLY','allow':True,'paused':False,'max_target_ticks':3}
LABELS=('unknown-intent','unknown-cancel','risk-before','late-partial','risk-after','confirmed-cancel')
ROOT=Path(__file__).resolve().parent
def admit(target,control,state):
    # Exact bounded artificial identity. Arbitrary strategy/real mode is not a supported path.
    need(type(target) is dict and canonical(target)==canonical(TARGET),'TARGET_SCOPE_HOLD')
    need(type(control) is dict and canonical(control)==canonical(CONTROL),'CONTROL_SCOPE_HOLD')
    need(state['phase']=='OPENING' and state['unknown'] is False and state['remaining']==0,'ACCOUNT_STATE_HOLD')
    q=target['target_ticks']-state['holding']
    need(type(q) is int and q==fx.FACTS[1]['quantity'],'FIXTURE_TARGET_DELTA_HOLD')
    need(risk_decision(state['cash'],state['holding'],control['paused'],state['remaining'],q)=='ACCEPTED_MOCK','RISK_HOLD')
    return {'scope':'FIXED_ARTIFICIAL_TARGET_INTENT_ONLY','target_sha256':sha(target),'control_sha256':sha(control),
            'fixture_source_id':'Q02','delta_ticks':q,'reserve_ticks':coupon_reserve(q),'real_orders':0,'external_dispatches':0}
def save(path,obj):
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'w') as f:
        f.write(canonical(obj)+'\n');f.flush();os.fsync(f.fileno())
    fd=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)
def child(db,label,fault=False):
    p=subprocess.run([sys.executable,'-B','-m','df_fr_c.unknown_effect','step',str(db),label]+(['--fault','postcommit'] if fault else []),cwd=ROOT,capture_output=True,text=True)
    need(p.returncode==0 or fault and p.returncode==71,'CHILD_HOLD')
    return p.returncode
def start(root):
    root.mkdir(mode=0o700)
    db=root/'mock.sqlite'
    fx.ledger._init_storage(db,fx.APP)
    child(db,'opening')
def run(root,target,control,stop_after_partial=False):
    # root path is newly-created isolated fixture directory only, not production.
    need(root.parent.resolve()==ROOT and root.name.startswith('case-') and not root.is_symlink(),'ROOT_SCOPE_HOLD')
    db=root/'mock.sqlite'
    need(db.is_file() and not db.is_symlink(),'DB_SCOPE_HOLD')
    lock=os.open(root/'writer.lock',os.O_WRONLY|os.O_CREAT|os.O_NOFOLLOW,0o600)
    try:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        state=fx.reconcile(db); ip=root/'intent.json'
        if not ip.exists():
            intent=admit(target,control,state);save(ip,intent)
        else:
            need(not ip.is_symlink(),'INTENT_IDENTITY_HOLD')
            need(canonical(target)==canonical(TARGET) and canonical(control)==canonical(CONTROL),'SCOPE_HOLD')
            # Immutable intent checked from opening state using original synthetic profile facts, not guessed from current balance.
            intent=admit(target,control,{'phase':'OPENING','unknown':False,'remaining':0,'holding':0,'cash':1000})
            need(json.loads(ip.read_text())==intent,'INTENT_IDENTITY_HOLD')
        # Authoritative fixed audit prefix before each action; never blindly replay an unknown external operation.
        n=state['source_facts']
        need(1<=n<=7,'PREFIX_HOLD')
        for i,label in enumerate(LABELS,2):
            if i<=n:continue
            fault=stop_after_partial and label=='late-partial'
            rc=child(db,label,fault)
            s=fx.reconcile(db);need(s['source_facts']==i,'CHILD_PREFIX_HOLD')
            if fault:
                need(rc==71 and s['unknown'],'FAULT_SCOPE_HOLD')
                return {'status':'HOLD_LOCAL_RESPONSE_LOST','source_facts':i,'reserve':s['reserve'],'real_orders':0}
        s=fx.reconcile(db)
        need(s['source_facts']==7 and s['unknown'] is False and s['remaining']==0,'TERMINAL_HOLD')
        return {'status':'PASS_FIXED_MOCK_TARGET_INTENT_FEEDBACK','source_facts':s['source_facts'],
                'ledger_events':s['ledger_events'],'posting_rows':s['posting_rows'],'cash':s['cash'],'holding':s['holding'],
                'fees':s['fees'],'reserve':s['reserve'],'feedback_scope':'MOCK_RESEARCH_ONLY',
                'actual_qualification':'NOT_RUN','real_orders':0,'external_dispatches':0}
    finally:os.close(lock)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('action',choices=('init','run','fault'))
    p.add_argument('--target-json');p.add_argument('--control-json');a=p.parse_args()
    try:
        need(a.root.parent.resolve()==ROOT and a.root.name.startswith('case-') and not a.root.is_symlink(),'ROOT_SCOPE_HOLD')
        if a.action=='init':start(a.root);result={'status':'CREATED_MOCK_ONLY'}
        else:result=run(a.root,json.loads(a.target_json) if a.target_json else TARGET,json.loads(a.control_json) if a.control_json else CONTROL,a.action=='fault')
        print(canonical(result))
    except (OSError,ValueError,TypeError,KeyError,ContractError):
        print('{"status":"HOLD","real_orders":0,"external_dispatches":0}');raise SystemExit(2)

