import runpy,copy,time,tempfile
from pathlib import Path
D=Path(__file__).resolve().parent
V=runpy.run_path(str(D/'versions.py'));O=V['O'];W=V['W'];A=V['A']
material={'fixture':'private typed model only'};digest=A.d(material)
economic={'reference_binding_material_private':material,'reference_binding_material_digest':digest,'generic_reference_binding_id':'fixture-old','bound_reference_version_id':'v0'}
r={k:economic[k] for k in ('reference_binding_material_digest','generic_reference_binding_id','bound_reference_version_id')};r['reference_binding_material_private']=copy.deepcopy(material)
assert V['verify_prior_binding_receipt'](economic,r)==material
for bad in ('reference_binding_material_digest','generic_reference_binding_id','bound_reference_version_id','reference_binding_material_private'):
 t=copy.deepcopy(r);t[bad]='wrong'
 try:V['verify_prior_binding_receipt'](economic,t)
 except ValueError:pass
 else:raise AssertionError(bad)
# Use actual native checkpoint *only* on a new synthetic local database.
with tempfile.TemporaryDirectory(prefix='rollover-synthetic-',dir=D) as tmp:
 db=Path(tmp)/'native.sqlite';O.init_db(db);rx=time.monotonic_ns();w=time.monotonic_ns()
 while w<=rx:w=time.monotonic_ns()
 prior={'economic':economic,'source_index':1,'trial_id':'f'*64,'source_scope':'fixture','session_id':'GEN-1-SEG-1','decision_cut_ns':w+1}
 e1={'record_index':1,'received_mono_ns':rx};item={'event':e1,'source_index':1,'seq':1,'witness':w}
 done=O.persist(db,item,prior,r);before=O.previous(db);pc={'window_id':prior['trial_id'],'source_index':1,'state_digest':W.digest(prior),'durable_witness_ns':done}
 rx2=time.monotonic_ns()
 while rx2<=done:rx2=time.monotonic_ns()
 w2=time.monotonic_ns()
 while w2<=rx2:w2=time.monotonic_ns()
 result={'event':{'record_index':2,'received_mono_ns':rx2,'open_ms':120000,'event_ms':179999,'session_id':'GEN-1-SEG-1','open':'1','close':'1'},'witness_mono_ns':w2,'cursor':{'namespace':'fixture','pending':True,'last_index':2,'last_witness_ns':w2,'last_open_ms':120000,'generation':1,'segment':1,'last_seq':2}}
 desc={'namespace':'fixture','symbol':'FIXTUREUSDT','boot':'fixture'}
 evidence=V['handoff_evidence'](O,db,prior,pc,desc,result,w2+1)
 assert evidence['prior']==prior and evidence['prior_receipt']==r and evidence['event']==result['event'] and O.previous(db)==before
 for bad in ('state','commit','event','late','seq_skip','seq_bool'):
  p,c,z=(copy.deepcopy(x) for x in (prior,pc,result))
  if bad=='state':p['economic']['bound_reference_version_id']='other'
  if bad=='commit':c['durable_witness_ns']+=1
  if bad=='event':z['event']['record_index']=3
  if bad=='late':z['event']['received_mono_ns']=done
  if bad=='seq_skip':z['cursor']['last_seq']=3
  if bad=='seq_bool':z['cursor']['last_seq']=True
  try:V['handoff_evidence'](O,db,p,c,desc,z,w2+1)
  except ValueError:pass
  else:raise AssertionError(bad)
 assert O.previous(db)==before
print('PASS native synthetic predecessor material/custody controls, no live source')
