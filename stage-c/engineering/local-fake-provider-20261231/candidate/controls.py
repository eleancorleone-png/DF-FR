import json,subprocess,sys,sqlite3
from pathlib import Path
from lifecycle import Q,Q2,sha,GRANTS,ACTIVATION,revoke_payload
import spot_offline as S
R=Path(__file__).resolve().parent
def call(c,a,o=None,code=0,fault='none'):
    cmd=[sys.executable,'-B',str(R/'lifecycle.py'),str(c),a,'--fault',fault]
    if o is not None:cmd+=['--json',json.dumps(o)]
    p=subprocess.run(cmd,capture_output=True,text=True,cwd=R);assert p.returncode==code,(p.returncode,p.stdout,p.stderr)
    return json.loads(p.stdout) if p.stdout else None
def t(n,q,v):
    target={'scope':'SYNTHETIC_TARGET_ONLY','strategy':q['strategy'],'version':q['version'],'account':q['account'],'source':q['source'],'qualification_sha':sha(q),'tick':n,'target_ticks':v}
    return {'schema':'synthetic-strategy-target-boundary/v1','mode':'OFFLINE_MOCK_ONLY','target':target,'grant':GRANTS[q['strategy']],'control_revision':1,'activation_sha':sha(ACTIVATION)}
def raw(i,n,side,qty,execution,status,last=0,cum=0,fee=0,trade=-1,order=101):
    c='SYN'+i[:32];cx=execution=='CANCELED';dec=S.decimal
    return {'subscriptionId':S.SUB,'event':{'e':'executionReport','E':102,'s':S.SYMBOL,'c':'CXL'+i[:32] if cx else c,'S':side,'o':'LIMIT','f':'GTC','q':dec(qty,3),'p':'250.00','P':'0','F':'0','g':-1,'C':c if cx else '', 'x':execution,'X':status,'r':'NONE','i':order,'l':dec(last,3),'z':dec(cum,3),'L':'250.00' if last else '0','n':dec(fee,2),'N':S.QUOTE if execution=='TRADE' else None,'T':101,'t':trade,'I':n,'w':False,'m':False,'M':False,'O':100,'Z':dec(cum*25,2),'Y':dec(last*25,2),'Q':'0','V':'NONE'}}
def count(c):
    with sqlite3.connect((c/'mock.sqlite').as_uri()+'?mode=ro',uri=True) as db:return db.execute('SELECT COUNT(*) FROM source_facts').fetchone()[0]
def start(name,v=3):
    c=R/('case-'+name);call(c,'init');call(c,'activate',ACTIVATION);i=call(c,'target',t(1,Q,v))['intent_id'];return c,i,{'intent_id':i}
def effect(c,i):return c/('provider-'+i+'.json')
c,i,o=start('author',4)
call(c,'send',o,code=2);call(c,'ingress',raw(i,1,'BUY',4,'NEW','NEW'),code=2);assert not effect(c,i).exists()
d=call(c,'prepare',o);assert d['dispatch_allowed'] is False and d['external_dispatches']==0
before=call(c,'inspect');n=count(c)
call(c,'ingress',raw(i,1,'BUY',4,'NEW','NEW'),code=2)
assert call(c,'send',o,code=72,fault='precommit') is None and call(c,'recover')==before and count(c)==n and not effect(c,i).exists()
assert call(c,'send',o,code=73,fault='post_effect') is None
s=call(c,'recover');assert s['uncertain'] and s['pending_send_attempted'] and s['local_send_attempt_count']==1 and count(c)==n+1 and effect(c,i).is_file()
h=effect(c,i).read_bytes()
s2=call(c,'send',o);assert s2['provider_status']=='HOLD_ATTEMPT_ALREADY_RECORDED_NO_RESEND' and effect(c,i).read_bytes()==h and count(c)==n+1
call(c,'target',t(2,Q,0),code=2);call(c,'abandon_unsent',o,code=2)
assert call(c,'recover_provider',o,code=72,fault='precommit') is None and call(c,'recover')==s and count(c)==n+1
assert call(c,'recover_provider',o,code=71,fault='postcommit') is None
s=call(c,'recover');assert s['order_status']=='NEW' and not s['uncertain'] and s['reserved_cash']==104 and count(c)==n+3
assert call(c,'recover_provider',o)==s and count(c)==n+3
p=raw(i,2,'BUY',4,'TRADE','PARTIALLY_FILLED',1,1,1,11)
s=call(c,'ingress',p);assert s['holding']==1 and s['cash']==974 and s['reserved_cash']==78
n=count(c);assert call(c,'ingress',p)==s and count(c)==n
# Wrong provider order identity cannot create a trusted report.
call(c,'ingress',raw(i,3,'BUY',4,'TRADE','PARTIALLY_FILLED',1,2,1,12,999),code=2);assert count(c)==n
call(c,'cancel_request',o)
s=call(c,'ingress',raw(i,3,'BUY',4,'TRADE','PARTIALLY_FILLED',2,3,1,12))
assert s['uncertain'] and s['cancel_pending'] and s['holding']==3 and s['cash']==923 and s['reserved_cash']==26
s=call(c,'ingress',raw(i,4,'BUY',4,'CANCELED','CANCELED',cum=3))
assert s['holding']==3 and s['reserved_cash']==0 and s['remaining']==0 and s['local_send_attempt_count']==1
assert call(c,'recover_provider',o)==s
i2=call(c,'target',t(2,Q2,0))['intent_id'];o2={'intent_id':i2};call(c,'prepare',o2);call(c,'send',o2);call(c,'recover_provider',o2)
s=call(c,'ingress',raw(i2,5,'SELL',3,'TRADE','FILLED',3,3,1,13,102));assert s['holding']==0 and s['cash']==997 and s['fees']==3 and s['local_send_attempt_count']==2
# Lost response before provider effect: irreversible uncertainty, no evidence absence inference.
cl,il,ol=start('lost-before');call(cl,'prepare',ol)
assert call(cl,'send',ol,code=71,fault='postcommit') is None and not effect(cl,il).exists()
s=call(cl,'recover');n=count(cl);assert s['uncertain'] and s['reserved_cash']==78 and s['pending_send_attempted']
r=call(cl,'recover_provider',ol);assert r['provider_status']=='HOLD_NO_LOCAL_PROVIDER_RECEIPT_NO_RESEND'
assert call(cl,'send',ol)['provider_status']=='HOLD_ATTEMPT_ALREADY_RECORDED_NO_RESEND' and count(cl)==n and not effect(cl,il).exists()
call(cl,'abandon_unsent',ol,code=2);call(cl,'target',t(2,Q,0),code=2)
call(cl,'ingress',raw(il,1,'BUY',3,'TRADE','FILLED',3,3,1,11),code=2);assert call(cl,'recover')==s
# Only never-prepared local intent, under intact durable source authority, can release reserve without any provider claim.
ca,ia,oa=start('abandon');before=call(ca,'inspect');n=count(ca)
assert call(ca,'abandon_unsent',oa,code=72,fault='precommit') is None and call(ca,'recover')==before and count(ca)==n
assert call(ca,'abandon_unsent',oa,code=71,fault='postcommit') is None
s=call(ca,'recover');assert s['status']=='RECONCILED_SYNTHETIC_ONLY' and s['local_abandoned_count']==1 and s['reserved_cash']==0 and s['ledger_events']==2 and s['cash']==1000 and s['local_send_attempt_count']==0
assert call(ca,'abandon_unsent',oa)==s and count(ca)==n+1
call(ca,'send',oa,code=2);call(ca,'prepare',oa,code=2)
assert call(ca,'target',t(2,Q,0))['delta']==0
# Prepared but never attempted stays conservative HOLD; pause/revoke prohibit provider effect.
for mode in ('pause','revoke'):
    cp,ip,op=start(mode);call(cp,'prepare',op)
    if mode=='pause':call(cp,'pause')
    else:call(cp,'revoke',revoke_payload(1))
    n=count(cp);call(cp,'send',op,code=2);call(cp,'abandon_unsent',op,code=2)
    assert not effect(cp,ip).exists() and count(cp)==n and call(cp,'recover')['remaining']==3
# Already attempted before revocation; exact recovery remains possible without new effect.
cr,ir,orr=start('revoke-outstanding');call(cr,'prepare',orr);call(cr,'send',orr);call(cr,'revoke',revoke_payload(1))
s=call(cr,'recover_provider',orr);assert s['revoked'] and s['order_status']=='NEW' and s['reserved_cash']==78
s=call(cr,'ingress',raw(ir,1,'BUY',3,'TRADE','FILLED',3,3,1,1));assert s['revoked'] and s['remaining']==0 and s['holding']==3
call(cr,'target',t(2,Q,0),code=2)
# Missing receipt after an attempt is not permission to create another local effect.
cm,im,om=start('lost-file');call(cm,'prepare',om);call(cm,'send',om)
effect(cm,im).rename(cm/'preserved-lost-receipt.json')
n=count(cm);assert call(cm,'recover_provider',om)['provider_status']=='HOLD_NO_LOCAL_PROVIDER_RECEIPT_NO_RESEND'
assert call(cm,'send',om)['provider_status']=='HOLD_ATTEMPT_ALREADY_RECORDED_NO_RESEND' and not effect(cm,im).exists() and count(cm)==n
# An unqualified caller cannot enter the boundary or generate a receipt.
cu=R/'case-unqualified';call(cu,'init');call(cu,'activate',ACTIVATION)
bad=t(1,Q,1);bad['grant']={**bad['grant'],'status':'RESEARCH_ONLY'}
call(cu,'target',bad,code=2);call(cu,'send',{'intent_id':'0'*64},code=2)
assert not list(cu.glob('provider-*')) and call(cu,'recover')['local_send_attempt_count']==0
rec={'status':'PASS_LOCAL_PROVIDER_AUTHOR_SYNTHETIC_ONLY','authority_before_effect':True,'local_provider_ack_only_no_matcher':True,'no_resend_after_attempt':True,'attempt_precommit_rollback_no_effect':True,'attempt_postcommit_lost_before_effect_hold':True,'actual_post_effect_receipt_loss_recovery':True,'receipt_reconciliation_precommit_postcommit_replay':True,'partial_cancel_late_fill_and_sell':True,'local_never_prepared_abandon_no_posting':True,'prepared_never_sent_conservative_hold':True,'pause_revoke_no_new_provider_effect':True,'revoked_outstanding_recovery':True,'missing_receipt_no_resend':True,'unqualified_no_provider_effect':True,'real_requests':0,'credentials_read':0,'real_orders':0,'external_dispatches':0,'actual_qualification':'NOT_RUN','actual_provider_authority':'NOT_RUN'}
with (R/'technical.json').open('x') as f:json.dump(rec,f,sort_keys=True)
print(json.dumps(rec,sort_keys=True))
