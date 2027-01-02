import os,sys,json,subprocess,sqlite3,pathlib,re
import lifecycle as L
R=pathlib.Path(__file__).resolve().parent
checks=0
def ck(ok):
 global checks
 assert ok
 checks+=1
def cli(root,act,obj=None,rc=0):
 v=[sys.executable,'-B',str(R/'lifecycle.py'),str(root),act]
 if obj is not None:v.extend(['--json',json.dumps(obj)])
 q=subprocess.run(v,capture_output=True,text=True,timeout=8)
 ck(q.returncode==rc)
 return json.loads(q.stdout) if q.returncode==0 else None
def facts(root):
 with sqlite3.connect((root/'mock.sqlite').as_uri()+'?mode=ro',uri=True) as db:return db.execute('SELECT COUNT(*) FROM source_facts').fetchone()[0]
def no_effect(x):return x['cash']==1000 and x['ledger_events']==2 and x['local_send_attempt_count']==x['local_cancel_attempt_count']==x['real_orders']==x['external_dispatches']==0
for suffix,setup in [('fifo',lambda f:os.mkfifo(f)),('unreadable',lambda f:(f.write_text('FIXTURE'),f.chmod(0))),('symlink',lambda f:f.symlink_to(R/'synthetic-missing'))]:
 root=R/('case-independent-'+suffix);cli(root,'init');f=root/('provider-'+'d'*64+'.json'); setup(f); n=facts(root); s=cli(root,'recover');ck(s['status']=='HOLD_CONTRADICTORY_SOURCE' and no_effect(s));ck(facts(root)==n+1);f.unlink();ck(cli(root,'inspect')==s);cli(root,'activate',L.ACTIVATION,rc=2);ck(facts(root)==n+1)
root=R/'case-independent-active';cli(root,'init');cli(root,'activate',L.ACTIVATION);f=root/'cancel-provider-INVALID.json';f.write_text('FIXTURE');n=facts(root);s=cli(root,'inspect');ck(s['status']=='HOLD_CONTRADICTORY_SOURCE' and no_effect(s));ck(facts(root)==n+1);f.unlink();ck(cli(root,'recover')==s);ck(facts(root)==n+1)
root=R/'case-independent-unrelated';cli(root,'init');f=root/'not-provider-fixture.json';f.write_text('FIXTURE');n=facts(root);ck(cli(root,'activate',L.ACTIVATION)['activated_synthetic_only']);ck(facts(root)==n+1)
print('INDEPENDENT_PASS',checks,'NETWORK=0 ORDERS=0')
