"""Actual archived source metadata progression through installed CLI; no raw/book replay."""
import hashlib,json,pathlib,sqlite3,subprocess,shutil
ROOT=pathlib.Path(__file__).resolve().parent
INDEX=pathlib.Path(__import__('sys').argv[1])
PIN='e1b1fc3da3e4cb5a05c302a25dc2f582784483eaa58b6fb9a04ad8e494e44f99'
FREEZE=1798333200000000000
CLI=ROOT/'venv/bin/df-fr'; CP=ROOT/'checkpoints'
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def files(p):return {x.name:h(x) for x in p.iterdir()}
def call(cut,maxn=8192,pin=PIN,d=CP,ok=True):
    proc=subprocess.run([str(CLI),'capture-index-consume',str(INDEX),str(d),str(cut),'--index-sha256',pin,'--max-messages',str(maxn)],capture_output=True,text=True,check=False)
    if ok:
        assert proc.returncode==0,proc.stderr
        return json.loads(proc.stdout)
    assert proc.returncode==2 and json.loads(proc.stderr)['reason']=='CAPTURE_PROGRESS_REJECTED'
def oracle(db,ordinal):
    return db.execute('SELECT count(*) FROM message WHERE ordinal<=?',(ordinal,)).fetchone()[0],dict(db.execute('SELECT asset,count(*) FROM book_record WHERE ordinal<=? GROUP BY asset',(ordinal,)))
assert h(INDEX)==PIN and not list(CP.iterdir())
db=sqlite3.connect(INDEX.resolve().as_uri()+'?mode=ro',uri=True);db.execute('PRAGMA query_only=ON')
lo,hi=db.execute('SELECT min(receive_ns),max(receive_ns) FROM message').fetchone()
mid=db.execute('SELECT receive_ns FROM message WHERE ordinal=6000').fetchone()[0]
assert 0<lo<=mid<hi<FREEZE-1
observations=[];checks=0;calls=0
def test_page(cut,budget):
    global checks,calls
    before=files(CP);r=call(cut,budget);calls+=1
    n,counts=oracle(db,r['last_ordinal']);counts={a:counts.get(a,0) for a in r['book_records_by_asset']}
    assert r['messages']==n and r['book_records_by_asset']==counts
    assert r['freshness']=='NOT_CURRENT_ARCHIVE_ONLY' and r['source_completeness']=='UNKNOWN_NOT_INFERRED' and not r['decision_eligible'] and r['real_orders']==r['real_market_requests']==0
    checks+=2
    x=r['page'];a,b=x['first_ordinal'],x['last_ordinal']
    if x['messages']:
        seq=db.execute('SELECT ordinal,receive_ns,message_type,raw_sha256 FROM message WHERE ordinal BETWEEN ? AND ? ORDER BY ordinal',(a,b)).fetchall()
        dig=hashlib.sha256((json.dumps(seq,sort_keys=True,separators=(',',':'),ensure_ascii=True)+'\n').encode()).hexdigest()
        assert dig==x['message_identity_sha256'] and len(seq)==x['messages'] and all(row[1]<=cut for row in seq) and x['messages']<=budget
        checks+=1
    if r['committed']:assert len(files(CP))==len(before)+1
    else:assert files(CP)==before
    checks+=1
    observations.append({k:r[k] for k in ('status','seq','committed','messages','book_records_by_asset','coverage','last_ordinal','checkpoint_sha256','page')})
    return r
before=test_page(lo-1,4096);assert before['messages']==0 and before['coverage']=='BEFORE_CAPTURE';checks+=1
while True:
    p=test_page(mid,4096)
    if p['status']!='MORE_AT_CUTOFF':break
assert p['messages']==db.execute('SELECT count(*) FROM message WHERE receive_ns<=?',(mid,)).fetchone()[0];checks+=1
repeat=test_page(mid,4096);assert not repeat['committed'] and repeat['status']=='NO_NEW_OBSERVATIONS';checks+=1
while True:
    p=test_page(hi+1,8192)
    if p['status']!='MORE_AT_CUTOFF':break
assert p['messages']==25000 and sum(p['book_records_by_asset'].values())==24963 and p['coverage']=='AFTER_CAPTURE';checks+=1
repeat=test_page(hi+1,8192);assert not repeat['committed'] and repeat['status']=='NO_NEW_OBSERVATIONS';checks+=1
# Existing 0.5.9 as-of path remains unchanged within the new installed package.
out=json.loads(subprocess.check_output([str(CLI),'capture-index-asof',str(INDEX),str(hi+1),'--index-sha256',PIN],text=True))
assert out['messages']==p['messages'] and out['book_records_by_asset']==p['book_records_by_asset'] and out['no_freshness_claim'];checks+=1
prior=files(CP)
for args in [(FREEZE,8192,PIN),(mid,8192,PIN),(hi+1,8192,'0'*64)]:
    call(*args,ok=False);calls+=1;assert files(CP)==prior;checks+=1
bad=ROOT/'tampered-checkpoints';shutil.copytree(CP,bad);last=sorted(bad.iterdir())[-1];obj=json.loads(last.read_text());obj['messages']-=1;last.write_text(json.dumps(obj,sort_keys=True,separators=(',',':'))+'\n')
tampered=files(bad);call(hi+1,8192,PIN,bad,False);calls+=1;assert files(bad)==tampered;checks+=1
db.close()
assert h(INDEX)==PIN and files(CP)==prior;checks+=1
print(json.dumps({'status':'PASS_SCOPED_ACTUAL_PRE_FREEZE_METADATA_CURSOR','checks':checks,'actual_consume_processes':calls,'source_index_sha256':PIN,'source_index_unchanged':True,'checkpoints':len(prior),'checkpoint_sha256':prior,'source_messages':25000,'source_book_records':24963,'observations':observations,'existing_asof_equal':True,'frozen_boundary_refused':True,'rollback_refused':True,'wrong_pin_refused':True,'tampered_checkpoint_refused':True,'no_raw_or_prices_read':True,'no_research_worker_rerun':True,'no_market_requests':True,'real_orders':0,'formal_B':'HOLD'},indent=2,sort_keys=True))
