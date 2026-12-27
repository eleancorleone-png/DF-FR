"""Targeted final guard regression; reuse completed actual checkpoint, no new source consumption."""
import hashlib,json,pathlib,shutil,subprocess
r=pathlib.Path(__file__).resolve().parent
source=pathlib.Path(__import__('sys').argv[1])
pin='e1b1fc3da3e4cb5a05c302a25dc2f582784483eaa58b6fb9a04ad8e494e44f99'
p=r/'checkpoints';bad=r/'tail-guard-bad';last=sorted(p.iterdir())[-1];state=json.loads(last.read_text())
sha=lambda q:hashlib.sha256(q.read_bytes()).hexdigest()
files=lambda q:{x.name:sha(x) for x in q.iterdir()}
before=files(p);assert sha(source)==pin
args=[str(r/'venv-final/bin/df-fr'),'capture-index-consume',str(source)]
def run(d):return subprocess.run(args+[str(d),str(state['cutoff_ns']),'--index-sha256',pin],capture_output=True,text=True)
good=run(p);assert good.returncode==0
g=json.loads(good.stdout);assert g['status']=='NO_NEW_OBSERVATIONS' and g['committed'] is False and g['messages']==25000 and files(p)==before
shutil.copytree(p,bad);q=sorted(bad.iterdir())[-1];z=json.loads(q.read_text())
z['page']['message_identity_sha256']='0'*64
q.write_text(json.dumps(z,sort_keys=True,separators=(',',':'),ensure_ascii=True)+'\n')
bad_hashes=files(bad);n=run(bad)
assert n.returncode==2 and json.loads(n.stderr)['reason']=='CAPTURE_PROGRESS_REJECTED' and files(bad)==bad_hashes
assert files(p)==before and sha(source)==pin
print(json.dumps({'status':'PASS_SCOPED_TAIL_PAGE_SOURCE_IDENTITY_GUARD','checks':3,'processes':2,'last_page_messages':state['page']['messages'],'same_completed_checkpoint_no_new':True,'valid_hex_wrong_tail_digest_refused':True,'source_and_checkpoint_unchanged':True,'new_market_requests':0,'raw_prices_read':False},sort_keys=True))
