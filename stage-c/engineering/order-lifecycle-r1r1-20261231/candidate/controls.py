import json,subprocess,sys,sqlite3
from pathlib import Path
from lifecycle import Q,Q2,sha
R=Path(__file__).resolve().parent
def call(c,a,o=None,code=0,fault='none'):
    cmd=[sys.executable,'-B',str(R/'lifecycle.py'),str(c),a,'--fault',fault]
    if o is not None:cmd+=['--json',json.dumps(o)]
    p=subprocess.run(cmd,capture_output=True,text=True,cwd=R);assert p.returncode==code,(p.returncode,p.stdout,p.stderr)
    return json.loads(p.stdout) if p.stdout else None
def target(n,q,v):
    return {'scope':'SYNTHETIC_TARGET_ONLY','strategy':q['strategy'],'version':q['version'],'account':q['account'],'source':q['source'],'qualification_sha':sha(q),'tick':n,'target_ticks':v}
def report(i,rid,order,side,kind,status,last=0,cum=0,cumfee=0,fee=0,trade=None):
    return {'scope':'SYNTHETIC_ORDER_REPORT_ONLY','source':'SYNTHETIC_TEST_SOURCE','report_id':rid,'intent_id':i,'order_id':order,'side':side,'execution':kind,'status':status,'last_qty':last,'cumulative_qty':cum,
            'last_price':25 if last else 0,'last_quote':last*25,'cumulative_quote':cum*25,'fee_asset':'PAPER' if kind=='TRADE' else None,'last_fee':fee,'cumulative_fee':cumfee,'trade_id':trade}
c=R/'case-author';call(c,'init')
i=call(c,'target',target(1,Q,4));id=i['intent_id'];assert i['remaining']==4 and i['reserved_cash']==104 and i['uncertain']
call(c,'target',target(2,Q2,3),code=2)
ack=report(id,'e1','ord1','BUY','ACK','NEW');s=call(c,'report',ack);assert s['order_status']=='NEW' and not s['uncertain']
r=report(id,'e2','ord1','BUY','TRADE','PARTIALLY_FILLED',1,1,1,1,'trade1')
before=call(c,'inspect');assert call(c,'report',r,fault='precommit',code=72) is None and call(c,'recover')==before
assert call(c,'report',r,fault='postcommit',code=71) is None
s=call(c,'recover');assert s['cash']==974 and s['holding']==1 and s['remaining']==3 and s['reserved_cash']==78
assert call(c,'report',r)==s
assert call(c,'report',{**r,'report_id':'alias'})==s
for bad in ({**r,'report_id':'fee_unknown','fee_asset':None},{**r,'report_id':'cum_gap','trade_id':'t2','cumulative_qty':3},{**r,'report_id':'order_conflict','order_id':'wrong','trade_id':'t2'}):call(c,'report',bad,code=2)
s=call(c,'unknown',{'intent_id':id});assert s['uncertain'] and s['reserved_cash']==78
s=call(c,'cancel_request',{'intent_id':id});assert s['cancel_pending'] and s['reserved_cash']==78
# Canceled cumulative greater than locally confirmed must not release uncertain responsibility.
bad=report(id,'e3','ord1','BUY','CANCEL','CANCELED',cum=3,cumfee=2)
call(c,'report',bad,code=2);assert call(c,'inspect')==s
late=report(id,'e4','ord1','BUY','TRADE','PARTIALLY_FILLED',2,3,2,1,'trade2');s=call(c,'report',late)
assert s['cash']==923 and s['holding']==3 and s['remaining']==1 and s['reserved_cash']==26 and s['cancel_pending'] and s['uncertain']
cancel=report(id,'e5','ord1','BUY','CANCEL','CANCELED',cum=3,cumfee=2);s=call(c,'report',cancel);assert s['reserved_cash']==0 and s['holding']==3
assert call(c,'report',cancel)==s
# SELL target zero, report may precede ACK; paper fee can be known zero.
i=call(c,'target',target(2,Q2,0));id2=i['intent_id'];assert i['reserved_units']==3
sell1=report(id2,'e6','ord2','SELL','TRADE','PARTIALLY_FILLED',1,1,0,0,'trade3');s=call(c,'report',sell1)
assert s['cash']==948 and s['holding']==2 and s['reserved_units']==2
call(c,'pause');call(c,'target',target(3,Q,1),code=2);call(c,'cancel_request',{'intent_id':id2})
sell2=report(id2,'e7','ord2','SELL','TRADE','FILLED',2,3,2,2,'trade4');s=call(c,'report',sell2)
assert s['cash']==996 and s['holding']==0 and s['fees']==4 and s['remaining']==0 and s['paused'] and s['ledger_events']==6
snap={'scope':'SYNTHETIC_ACCOUNT_SNAPSHOT_ONLY','source':'SYNTHETIC_TEST_SOURCE',**{k:s[k] for k in ('cash','holding','remaining','reserved_cash','reserved_units')}}
assert call(c,'snapshot',snap)['snapshot']=='MATCHED_SYNTHETIC_ONLY'
assert call(c,'snapshot',{**snap,'cash':997})['status']=='HOLD_CONTRADICTORY_SOURCE'
assert call(c,'recover')['status']=='HOLD_CONTRADICTORY_SOURCE'
# Confirmed terminal order + unseen later trade must HOLD new admission and not invent ledger fact.
cc=R/'case-conflict';call(cc,'init');res=call(cc,'target',target(1,Q,2));iid=res['intent_id'];call(cc,'cancel_request',{'intent_id':iid})
s0=call(cc,'report',report(iid,'x1','ordA','BUY','CANCEL','CANCELED'))
s1=call(cc,'report',report(iid,'x2','ordA','BUY','TRADE','PARTIALLY_FILLED',1,1,1,1,'xt1'))
assert s1['status']=='HOLD_CONTRADICTORY_SOURCE' and s1['cash']==s0['cash'] and s1['ledger_events']==s0['ledger_events']
call(cc,'target',target(2,Q,1),code=2)
# Explicit reject after unknown, exact zero quantity, no effect.
cr=R/'case-reject';call(cr,'init');res=call(cr,'target',target(1,Q,2));iid=res['intent_id'];s=call(cr,'report',report(iid,'x1','ordR','BUY','REJECT','REJECTED'));assert s['remaining']==0 and s['cash']==1000 and s['ledger_events']==2
# Zero target creates no order
s=call(cr,'target',target(2,Q2,0));assert s['remaining']==0 and s['ledger_events']==2
# Unpaused snapshot mismatch blocks future admission and never manufactures balance changes.
cs=R/'case-snapshot';base=call(cs,'init')
bad={'scope':'SYNTHETIC_ACCOUNT_SNAPSHOT_ONLY','source':'SYNTHETIC_TEST_SOURCE',**{k:base[k] for k in ('cash','holding','remaining','reserved_cash','reserved_units')}}
bad['cash']=999;s=call(cs,'snapshot',bad)
assert s['status']=='HOLD_CONTRADICTORY_SOURCE' and s['cash']==1000 and s['ledger_events']==2
call(cs,'target',target(1,Q,1),code=2)
bad['cash']=1000;assert call(cs,'snapshot',bad)['status']=='HOLD_CONTRADICTORY_SOURCE'
# Existing pending report may resolve after mismatched snapshot but hold remains; never new risk.
cp=R/'case-snapshot-pending';call(cp,'init');i=call(cp,'target',target(1,Q,2));iid=i['intent_id']
bad={'scope':'SYNTHETIC_ACCOUNT_SNAPSHOT_ONLY','source':'SYNTHETIC_TEST_SOURCE',**{k:i[k] for k in ('cash','holding','remaining','reserved_cash','reserved_units')}}
bad['cash']=999;call(cp,'snapshot',bad)
s=call(cp,'report',report(iid,'p1','ordP','BUY','TRADE','FILLED',2,2,1,1,'pt1'))
assert s['status']=='HOLD_CONTRADICTORY_SOURCE' and s['holding']==2 and s['reserved_cash']==0
call(cp,'target',target(2,Q,1),code=2)
# Actual independent HOLD repro: same report ID changed economically valid fee after terminal.
def nsource(c):
    with sqlite3.connect((c/'mock.sqlite').as_uri()+'?mode=ro',uri=True) as db:return db.execute('SELECT COUNT(*) FROM source_facts').fetchone()[0]
ct=R/'case-report-id-conflict';call(ct,'init')
a=call(ct,'target',target(1,Q,2));iid=a['intent_id'];r=report(iid,'sameR','ordT','BUY','TRADE','FILLED',2,2,1,1,'sameT')
base=call(ct,'report',r);n=nsource(ct)
assert call(ct,'report',r)==base and nsource(ct)==n
alias={**r,'report_id':'aliasR'}
assert call(ct,'report',alias)==base and nsource(ct)==n+1
assert call(ct,'report',alias)==base and nsource(ct)==n+1
conflict={**r,'last_fee':0,'cumulative_fee':0}
# Malformed/unrelated source never becomes trusted conflict event.
for bad in ({**conflict,'source':'UNAUTHORIZED'},{**conflict,'order_id':'unrelated'},{**conflict,'intent_id':'0'*64},{**conflict,'last_fee':3,'cumulative_fee':3},{**conflict,'last_qty':0}):
    call(ct,'report',bad,code=2);assert nsource(ct)==n+1 and call(ct,'inspect')==base
assert call(ct,'report',conflict,fault='precommit',code=72) is None
assert nsource(ct)==n+1 and call(ct,'recover')==base
assert call(ct,'report',conflict,fault='postcommit',code=71) is None
held=call(ct,'recover');assert held['status']=='HOLD_CONTRADICTORY_SOURCE' and held['ledger_events']==base['ledger_events'] and held['cash']==base['cash'] and held['fees']==base['fees'] and nsource(ct)==n+2
assert call(ct,'report',conflict)==held and nsource(ct)==n+2
call(ct,'target',target(2,Q,1),code=2)
# The original alternate report identity is reserved and a conflicting alias is durable.
changed_alias={**alias,'last_fee':0,'cumulative_fee':0}
assert call(ct,'report',changed_alias)==held and nsource(ct)==n+3
assert call(ct,'report',changed_alias)==held and nsource(ct)==n+3
# New report ID, existing trade ID, changed fee while pending; retain reserve and allow known remaining resolution.
cp=R/'case-trade-id-conflict-pending';call(cp,'init');a=call(cp,'target',target(1,Q,3));iid=a['intent_id']
r=report(iid,'r1','ordP','BUY','TRADE','PARTIALLY_FILLED',1,1,1,1,'t1');base=call(cp,'report',r);n=nsource(cp)
conflict={**r,'report_id':'r2','last_fee':0,'cumulative_fee':0}
held=call(cp,'report',conflict);assert held['status']=='HOLD_CONTRADICTORY_SOURCE' and held['ledger_events']==base['ledger_events'] and held['reserved_cash']==52 and held['cash']==base['cash'] and nsource(cp)==n+1
assert call(cp,'report',conflict)==held and nsource(cp)==n+1
call(cp,'target',target(2,Q,1),code=2)
s=call(cp,'report',report(iid,'r3','ordP','BUY','TRADE','FILLED',2,3,2,1,'t2'))
assert s['holding']==3 and s['reserved_cash']==0 and s['status']=='HOLD_CONTRADICTORY_SOURCE' and s['ledger_events']==base['ledger_events']+1
call(cp,'target',target(2,Q,1),code=2)
# Exact changed-fee alternate ID contradiction when terminal as original independent counterexample.
cx=R/'case-terminal-trade-id-conflict';call(cx,'init');a=call(cx,'target',target(1,Q,1));iid=a['intent_id']
r=report(iid,'r1','ordX','BUY','TRADE','FILLED',1,1,1,1,'t1');base=call(cx,'report',r)
x=call(cx,'report',{**r,'report_id':'r2','last_fee':0,'cumulative_fee':0})
assert x['status']=='HOLD_CONTRADICTORY_SOURCE' and x['ledger_events']==base['ledger_events'] and x['cash']==base['cash']
call(cx,'target',target(2,Q,0),code=2)
rec={'status':'PASS_SYNTHETIC_ORDER_LIFECYCLE_R1R1_AUTHOR','durable_duplicate_economic_conflict_cases':4,'malformed_unrelated_no_authority_cases':5,'alias_id_durable_no_posting':True,'conflict_precommit_rollback_and_postcommit_reopen':True,'pending_known_report_settled_hold_retained':True,'partial_reports':3,'full_fill_reports':1,'cancel_with_late_fill':True,'cumulative_gap_denied_without_release':True,'trade_duplicate_no_new_effect':True,'unknown_recovery':True,'zero_fee_supported':True,'sell_reserve':True,'paused_existing_report_allowed':True,'terminal_conflict_holds_without_posting':True,'precommit_atomic_rollback':True,'postcommit_exact_reopen':True,'snapshot_match_mismatch_controls':4,'snapshot_conflict_persists_no_new_risk':True,'snapshot_existing_report_resolves_hold_retained':True,'explicit_reject':True,'no_op':True,'real_orders':0,'external_dispatches':0,'actual_qualification':'NOT_RUN','matcher':'NOT_RUN_INJECTED_SYNTHETIC_REPORTS_ONLY'}
with (R/'technical.json').open('x') as f:json.dump(rec,f,sort_keys=True)
print(json.dumps(rec,sort_keys=True))

