import hashlib,json,sqlite3,pathlib
P=pathlib.Path(__file__).parent
sha=lambda b:hashlib.sha256(b).hexdigest()
f=json.loads((P/'freeze.json').read_text())
r=json.loads((P/'result.json').read_text())
for k,v in f['source_pins'].items(): assert sha((P/k).read_bytes())==v
results={}
for name,route in [('feedback',['A','C']),('no_feedback',['A','B']),('crash',['A'])]:
 path=P/'dbs_corrected'/f'{name}.db'
 db=sqlite3.connect(f'file:{path}?mode=ro',uri=True)
 assert db.execute('pragma integrity_check').fetchone()==('ok',)
 tasks=db.execute('select k,id,state from tasks order by rowid').fetchall()
 exposures=db.execute('select k,known_development from exposure order by rowid').fetchall()
 vals=db.execute('select k,id,result from effects order by rowid').fetchall()
 used=db.execute('select used from budget').fetchone()[0]
 negatives=db.execute('select claim,scope from negatives').fetchall()
 assert [i for _,i,_ in tasks]==route
 assert used==len(route) and exposures==[(k,1) for k,_,_ in tasks]
 if name=='crash':
  assert tasks[0][2]=='HOLD_UNKNOWN' and vals==[] and negatives==[]
 else:
  assert all(t[2]=='COMMITTED' for t in tasks)
  assert [(k,i,json.loads(v)) for k,i,v in vals]==[(x['key'],x['task'],x['result']) for x in r['arms'][name]['route']]
  assert negatives==[('unconditional_every_snapshot_reset','UNIVERSAL_RESET_CLAIM_ONLY')]
 db.close()
 results[name]={'route':route,'reserved_units':used,'effects':len(vals),'exposures':len(exposures),'sqlite_sha256':sha(path.read_bytes()),'integrity':'ok'}
print(json.dumps({'status':'PASS_READ_ONLY_AUDIT','source_pins':len(f['source_pins']),'dbs':results,'fresh_information':0,'alpha_units':0},sort_keys=True))
