from pathlib import Path
from hashlib import sha256
import json,subprocess,sys,sqlite3
from df_fr_c.shortfall_oracle import STATES,LINKS,POSTINGS
ROOT=Path(__file__).resolve().parent
db=ROOT/'shortfall.sqlite'
old=ROOT.parent/'stage-c-pool-attribution-20261227'/'attribution.sqlite'
def digest(p):return sha256(p.read_bytes()).hexdigest()
oldhash=digest(old);checks=[];commands=[]
def ck(name,cond):
    checks.append({'name':name,'pass':bool(cond)})
    if not cond:raise AssertionError(name)
def call(*args,code=0):
    p=subprocess.run([sys.executable,'-B','-m','df_fr_c.shortfall',*args],cwd=ROOT,capture_output=True,text=True)
    commands.append({'args':list(args),'returncode':p.returncode,'stdout':json.loads(p.stdout),'stderr_empty':not p.stderr})
    ck('exit '+str(len(commands)),p.returncode==code and not p.stderr)
    return json.loads(p.stdout)
def view(i):
    h=digest(db);v=call('reconcile',db.name)
    ck('read unchanged '+str(i),digest(db)==h)
    vals=tuple(v[k] for k in ('cash','remaining','reserve','nominal_available','reserve_shortfall','fee','cancel_unknown','ledger_events'))
    ck('literal state '+str(i),vals==STATES[i] and v['source_facts']==i and v['available_for_new_risk'] is None and v['new_risk_authorized'] is False)
    return v
call('init',db.name);view(0)
call('step',db.name,'opening');view(1)
call('step',db.name,'unknown-reserve');view(2)
call('step',db.name,'confirmed-fee');v=view(3);ck('fee accounted in shortfall',v['risk_status']=='HOLD_SHORTFALL')
h=digest(db);ck('fee replay',call('step',db.name,'confirmed-fee')['status']=='REPLAY_NO_NEW_EFFECT' and digest(db)==h)
call('step',db.name,'conflict-fee',code=2);ck('conflict unchanged',digest(db)==h)
call('step',db.name,'confirmed-cancel-1',code=2);ck('premature release refused',digest(db)==h)
call('step',db.name,'cancel-unknown');view(4)
call('step',db.name,'risk-probe');view(5)
call('step',db.name,'confirmed-cancel-1');view(6)
h=digest(db);ck('cancel replay',call('step',db.name,'confirmed-cancel-1')['status']=='REPLAY_NO_NEW_EFFECT' and digest(db)==h)
call('step',db.name,'confirmed-cancel-2');v=view(7);ck('shortfall resolved not authority',v['risk_status']=='HOLD_UNRESOLVED')
h=digest(db)
with sqlite3.connect(db.as_uri()+'?mode=ro',uri=True) as c:
    ck('literal links',c.execute('SELECT source_id,linked_event FROM source_facts ORDER BY seq').fetchall()==list(LINKS))
    ck('literal postings',c.execute('SELECT event_id,mock_account,unit,delta FROM postings ORDER BY event_id,ordinal').fetchall()==[(f'L{i:02}',*r) for i,p in enumerate(POSTINGS,1) for r in p])
    ck('integrity and FK',c.execute('PRAGMA integrity_check').fetchone()==('ok',) and not c.execute('PRAGMA foreign_key_check').fetchall())
ck('direct read unchanged',digest(db)==h);ck('original closed DB unchanged',digest(old)==oldhash)
print(json.dumps({'scope':'FIXED_ARTIFICIAL_NO_FUNDS','status':'PASS','checks':checks,'commands':commands,'db_sha256':h,'old_db_sha256':oldhash},sort_keys=True,indent=2))
