import json, pathlib, sqlite3, hashlib
P=pathlib.Path(__file__).parent;r=json.loads((P/'result.json').read_bytes())
counts={'PAUSED':0,'PROCESSED':0};total=0
for x in r['records']:
 winner=next(z for z in x['race_decisions'] if z!='STALE');counts[winner]+=1
 with sqlite3.connect(f'file:{P/("race-"+str(x["trial"])+".db")}?mode=ro',uri=True) as db:
  assert db.execute('pragma integrity_check').fetchone()==('ok',)
  s,cur,rev=db.execute('select state,cursor,rev from job').fetchone()
  assert s=='STOPPED' and rev==2 and cur==(winner=='PROCESSED')
  assert db.execute('select count(*) from effects').fetchone()==(cur,)
  records={k:json.loads(v) for k,v in db.execute('select cmd,result from commands')}
  assert len(records)==4 and records['lost-stop']['decision']=='STOPPED' and records['late']['decision']=='REJECT_TRANSITION'
  total+=cur
assert sum(counts.values())==8 and set(counts)=={'PAUSED','PROCESSED'} and all(counts.values())
print(json.dumps({'status':'PASS_READ_ONLY_AUDIT','counts':counts,'total_effects':total,'race_count':len(r['records']),'all_final_stopped':True,'actual_owner_private_access':'NOT_RUN'},sort_keys=True))
