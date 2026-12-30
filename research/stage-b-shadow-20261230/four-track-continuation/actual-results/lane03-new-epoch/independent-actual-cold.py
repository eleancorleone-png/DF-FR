import pathlib,hashlib,json,stat,os
P=pathlib.Path('/home/northstarlab/df-fr-sixteen-forward-lane03-20261230-private');D=pathlib.Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
checks=0
def ck(ok):
 global checks
 assert ok
 checks+=1
pins={'consumer.py':'206af70c5016ab714f1dff9d85083be53d68c2f3afe9f051ad023ce41f1f9e8d','forward.py':'5b065e39e8bee22b2c88cfa30c51cd418474cd454cd6dec2a3590fcf1d815c71','controls.py':'3361124cfce4b44d254467539780c4e32c543d666fbe08ba66c9aed90f9898e0','protocol.json':'1471d003b6c1a087492255b16889304d532282c92cba1c12ffeed88edeee5583','lock.json':'a4aeebd745deff2c78714728840fdd477416c1cc622847fba906030a995eac6f'}
for n,h in pins.items():ck(sha(P/n)==h)
safe=json.loads((P/'technical.json').read_text());sup=json.loads((P/'launcher-technical.json').read_text());wit=json.loads((P/'final-witness.json').read_text())
ck(wit=={'status':'FINAL_GUARDED_REFERENCE_COMMIT','technical_sha256':sha(P/'technical.json')})
ck(sup=={'exit_code':0,'final_witness_exists':True,'new_get':0,'new_ws':0,'process_ended':True,'real_orders':0,'status':'PASS_LANE03_NEW_EPOCH_SUPERVISOR','technical_exists':True,'terminal_hold':False})
ck(safe['status']=='PASS_NEW_LANE03_SIXTEEN_FORWARD_COMPETITION_REFERENCE_ONLY')
for k,v in {'absolute_clock':'HOLD','cross_boot_db_custody':'UNKNOWN_NO_PERSISTED_BOOT','formal_qualification':'NOT_EVALUATED','baseline_candidates':12,'candidate_count':16,'new_candidates':4,'decision_commits':13,'warmup_bars':6,'reference_intervals':11,'reference_updates':352,'subsequent_committed_bars':12,'new_get':0,'new_ws':0,'real_orders':0,'data_hashes_output':0,'economic_values_output':0,'market_values_output':0,'signal_values_output':0,'virtual_fills':False}.items():ck(safe[k]==v)
for prefix in ('decision','commit'):
 expected={f'{prefix}-{i}.private.json' for i in range(1,14)}
 ck({f.name for f in P.glob(prefix+'-*.private.json')}==expected)
 for f in expected:
  q=P/f;ck(q.is_file() and not q.is_symlink() and stat.S_IMODE(q.stat().st_mode)==0o600 and q.stat().st_size>0)
ck(not any('terminal-hold' in f.name for f in P.iterdir()))
out={'status':'PASS_SCOPED_LANE03_TECHNICAL_COLD','checks':checks,'decisions':13,'commits':13,'future_bars':12,'intervals':11,'reference_updates':352,'new_get':0,'new_ws':0,'orders':0,'fills':False,'economic_values_read':0,'private_decisions_read':0,'market_values_read':0,'formal_qualification':'NOT_EVALUATED','cross_boot_db_custody':'UNKNOWN_NO_PERSISTED_BOOT','technical_witness_match':True}
print(json.dumps(out,sort_keys=True))
with (D/'cold-technical.json').open('x') as f:json.dump(out,f,sort_keys=True);f.flush();os.fsync(f.fileno())

