"""One no-new installed CLI regression on an existing completed metadata cursor."""
import pathlib,sys,json,hashlib,subprocess
root=pathlib.Path(__file__).resolve().parent
index,cp=map(pathlib.Path,sys.argv[1:3])
pin='e1b1fc3da3e4cb5a05c302a25dc2f582784483eaa58b6fb9a04ad8e494e44f99'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
files=lambda:{p.name:sha(p) for p in cp.iterdir()}
before=files();assert len(before)==6 and sha(index)==pin
tail=sorted(cp.iterdir())[-1];state=json.loads(tail.read_text())
p=subprocess.run([str(root/'venv/bin/df-fr'),'capture-index-consume',str(index),str(cp),str(state['cutoff_ns']),'--index-sha256',pin],capture_output=True,text=True)
assert p.returncode==0,p.stderr
r=json.loads(p.stdout)
assert r['status']=='NO_NEW_OBSERVATIONS' and r['committed'] is False and r['seq']==6 and r['checkpoint_sha256']==sha(tail)
assert r['page']['messages']==0 and r['messages']==25000 and sum(r['book_records_by_asset'].values())==24963 and r['last_ordinal']==24999
assert r['freshness']=='NOT_CURRENT_ARCHIVE_ONLY' and not r['decision_eligible'] and r['real_orders']==r['real_market_requests']==0
assert files()==before and sha(index)==pin
print(json.dumps({'status':'PASS_INSTALLED_0511_POST1_COMPLETED_CURSOR_NO_NEW','actual_installed_processes':1,'checkpoint_count':6,'checkpoint_sha256':r['checkpoint_sha256'],'last_ordinal':r['last_ordinal'],'messages':r['messages'],'book_records':sum(r['book_records_by_asset'].values()),'page_messages':r['page']['messages'],'committed':r['committed'],'source_and_checkpoint_unchanged':True,'no_market_request':True,'no_real_orders':True},sort_keys=True))
