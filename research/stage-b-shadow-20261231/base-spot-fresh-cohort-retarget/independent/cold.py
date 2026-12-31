import ast,sys,json,sqlite3,time
from pathlib import Path
h=Path.home();r=h/'df-fr-base-spot-observer-long-r1r2-20261231-private';old=h/'df-fr-autonomous-lane03-observer-long-r1r2-20261230-private'
sys.path.insert(0,str(r));import observer as O
checks=0
def ck(x):
 global checks
 assert x;checks+=1
def fail(fn,reason):
 try:fn()
 except ValueError as e:ck(str(e)==reason)
 else:raise AssertionError('expected failure')
ck(O.h(r/'observer.py')=='515787b03b31d7ce3186843e9f9fadacb21ad28f7050d8d4966488771ca7e1e5')
ck(O.h(old/'observer.py')=='9bdc459c002089fb0f1c9465a1f21cffa523532e7470dee6a6d20cc4593ae44d')
f=lambda p:{n.name:ast.dump(n,include_attributes=False) for n in ast.parse(p.read_text()).body if isinstance(n,ast.FunctionDef)}
a,b=f(old/'observer.py'),f(r/'observer.py')
for name in a.keys()-{'source_module','auth','actual'}:ck(a[name]==b[name])
ck(O.MAX_REFERENCE_BARS==240 and O.MAX_FRESH==191 and O.MAX_POPULATION==16 and O.MAX_OBSERVATION_SECONDS==12060)
ck(not any((r/n).exists() for n in ('authorization.json','native-run-private','manifest.json','manifest.private.json')))
fail(O.auth,'ACTUAL_DISABLED')
module=O.build_consumer(True);src=O.source_module();binding=src.source_binding()
for p in [O.BASE_SPOT/'spot-expansion-r2/lane-02/binding.private.json',O.BASE_SPOT/'spot-metadata-refresh-lane-r1/lane-03/binding.private.json']:
 ck(binding['source']!=json.loads(p.read_text())['source'])
ck(binding['identity']['symbol'] not in ('BTCUSDT','ETHUSDT'))
epoch=src.service_witness();ck(epoch['boot']==Path('/proc/sys/kernel/random/boot_id').read_text().strip());ck(Path(epoch['fragment']).resolve()==O.SPOT_UNIT.resolve())
src.guard(epoch,time.monotonic_ns()+10**9)
dbpath=src.LANE/'live.sqlite';cut=time.monotonic_ns()
with sqlite3.connect(dbpath.as_uri()+'?mode=ro',uri=True) as db:
 db.execute('PRAGMA query_only=ON');db.execute('BEGIN')
 ck(db.execute('select scope,source from meta where singleton=1').fetchone()==(binding['scope'],binding['source']))
 ck(db.execute("select count(*) from sessions where state='ACTIVE'").fetchone()==(1,))
 ck(db.execute("select count(*) from segments where state='ACTIVE'").fetchone()==(1,))
 g,s,n,cn=db.execute("select s.generation,s.segment,s.last_index,t.connected_mono from segments s join sessions t on s.generation=t.generation where s.state='ACTIVE'").fetchone()
 ck(epoch['start_mono_ns']<=cn<cut)
 ck(db.execute("select count(*) from observations where generation=? and segment=? and received_mono<=?",(g,s,cn)).fetchone()==(0,))
 witnessed=db.execute("select count(*) from observations where generation=? and segment=? and witness_mono>received_mono and witness_mono<=?",(g,s,cut)).fetchone()[0]
 ck(not db.execute("select 1 from sessions where state='HOLD' union select 1 from segments where state='HOLD' limit 1").fetchone());db.rollback()
wrong={**epoch,'invocation':'different'}
fail(lambda:src.guard(wrong,time.monotonic_ns()+10**9),'SOURCE_PROCESS_CHANGED')
p={str(k):v for k,v in O.PINS.items()}
auth={'scope':'ONE_NEW_BASE_SPOT_READ_ONLY_LONG_AUTO_REFERENCE_FRESH_CUT_PILOT','observer_sha256':O.h(r/'observer.py'),'pins':p,'source_epoch':epoch,'source_scope':binding['scope'],'source':binding['source'],'generation':g,'segment':s}
O.validate_authorization(auth,epoch,binding,g,s,O.h(r/'observer.py'),p);ck(True)
for key,val in [('source_epoch',wrong),('source','wrong'),('generation',g+1),('segment',s+1),('observer_sha256','wrong'),('source_scope','wrong'),('pins',{})]:
 fail(lambda:O.validate_authorization({**auth,key:val},epoch,binding,g,s,O.h(r/'observer.py'),p),'ACTUAL_AUTH')
if n<50:fail(lambda:src.snapshots(dbpath,binding,epoch,cut=cut),'IMMATURE_50')
else:
 snap=src.snapshots(dbpath,binding,epoch,cut=cut);ck(snap['generation']==g and snap['segment']==s and len(snap['rows'])==50);ck(all(row['event']['received_mono_ns']>cn for row in snap['rows']))
ck(not (r/'authorization.json').exists() and not (r/'native-run-private').exists())
print(json.dumps({'status':'PASS_SOURCE_RETARGET_DELTA_COLD','checks':checks,'current_generation_witnesses':witnessed,'preheat_mature':n>=50,'source_current_boot':True,'actual_authorization_created':False,'actual_run_created':False,'raw_values_output':0,'economic_values_output':0,'new_requests':0},sort_keys=True))
