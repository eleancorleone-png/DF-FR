import copy,json,random,hashlib,sys,os
from pathlib import Path
import types
ROOT=Path(__file__).resolve().parent
FILES={"r3.py":"7062a4309f7d3982e1879659e08fc2bf684a579d5b312af1bf65b55727571e76","desc.json":"01f9beb66b704df9dd11f27ba13581be4d85367d5111f41534a3c001d93cad81","core.py":"894b54653c65866de023c10a22a04dd5608408f630aec88b0c0eb63bef44e650","intake.py":"3253778f8322119afc38b43c3303fb1c0b18782c9be1c5b93a6769d41ebd73ff","strategy.py":"7ef85b0b540e2c51f115d6ef118e7ce066bd8520c0dcc252f99c00c18151d299","arrival.py":"63861ec0476569f6b336aabaf35e843bac93a77661680c9cebd1b876747b94eb","online.py":"2d9efe71e9c6a687e408cf814650258d381548fd637c31bf34e8e28a42c1f51c","mutator.py":"24ceb321d21c25faff24eb6435edebe83bc9a0eba25193627f3c9a040d6c5f22","controls.py":"b7fd95b281dec63291173b0b99273d1dd36d01c13dfbb53c1ff1b372cb466e0b","kb.json":"f64794da553ef46459be1b9c7894dcc79176f42efb1302e7218e244609caaa7c","ast.txt":"2332e393dced8df2590ffc925d4eda48d2a453729524505bb063c99cacfb0857","daily.txt":"fe7007afb2009bbe8f23dbb622d764544b55b229647ee7aab8403854458c1783","rsi.txt":"e1757a2bb03f71cef67fd4a85f62bb5c2c7cceec532f324433a0fcec4beb19a6","economic.txt":"8a08aee2f557e99db9123348bc79145bcfab5c2c6002e38c5757c64ebdab1697","ta_utils.txt":"f1f26e33f1ef2ce6e2b4c8d5f32d8529c0197648025f94949d09a9222a524590","ta_trend.txt":"fa5c348404266086cbcf54305ab342e2841b24e5a9f42091a4a7df5b32c12c7a","ta_momentum.txt":"e6e1624dfcb4ad55dfbc6ff80a5908c2c05b7817efd35a4dbe1a5f25d493a3d7","ta_volatility.txt":"9d08f627b2f9069e9f3e72d1edbceab8d7512006246aef3e6001e6ea3295afc8","ta_volume.txt":"a9fc634050ef81defcb2fe37284fa5310242dbee80ae381ab26f225ac74f8984","ta_license.txt":"f4be1f16528123c4f41c55b91d52b7c07c12022f6acd75a7c4b3e461434600f0"}
def need(ok,why):
 if not ok:raise ValueError(why)
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def dig(v):return hashlib.sha256(canon(v)).hexdigest()
def raw(n):
 p=ROOT/n;need(p.is_file() and not p.is_symlink(),'FIXED_SOURCE_FILE')
 b=p.read_bytes();need(hashlib.sha256(b).hexdigest()==FILES[n],'SOURCE_PIN:'+n);return b.decode()
def bundle():
 def module(n):
  m=types.ModuleType('sealed_'+n[:-3]);exec(compile(raw(n),n,'exec'),m.__dict__);return m
 r3,core,intake,strategy,arrival,online,mutator,controls=[module(n+'.py') for n in ('r3','core','intake','strategy','arrival','online','mutator','controls')]
 sources={n[:-4]:raw(n) for n in FILES if n.endswith('.txt')}
 return r3,core,intake,strategy,arrival,online,mutator,controls,sources,raw('desc.json'),raw('kb.json'),raw('r3.py'),raw('core.py'),raw('strategy.py')
def fixture(b):
 r3,_,intake,*_=b;D=86400000;base=D*20000
 binding={"source_id":"artificial-online-daily","venue":"SYNTHETIC","instrument":"SYNTHETIC.DAILY","product":"SPOT","timeframe_seconds":86400,"base_unit":"base_qty","boot_id":"ARTIFICIAL_BOOT_2","clock_state":"ARTIFICIAL_SAME_BOOT","source_lock_sha256":"b"*64}
 rows=[]
 for i,r in enumerate(r3.fixture(3031,84)):
  end=base+(i+1)*D;rx=end+9+i%7;mono=(i+1)*D*1000000+9000+i%9*100
  rows.append({"index":i,"open_ms":end-D,"end_exclusive_ms":end,"received_wall_ms":rx,"commit_wall_ms":rx+3,"received_mono_ns":mono,"commit_mono_ns":mono+200,"closed":True,"ohlc":[str(r[k]) for k in ("open","high","low","close")],"base_qty":str(r["base_qty"])})
 return binding,rows
def receipt(b,binding,rows,n):return {"schema":b[2].SCHEMA,"binding":binding,"rows":rows[:n]}
ROUTE_FIELDS=('history','route_weights','prior_target','candidate_weights','wealth','last_locked','last_settled','last_op_wall','last_op_mono')
def pack(owner,step,op):
 q=owner.route;s=q.session
 return {"step":step,"operation":op,"receipt":s.receipt,"scope":q.scope,"records":list(s._records.items()),"cal":list(s._cal.items()),"recipes":s._recipes,"lineage":s._lineage,
 "rng":owner.rng.getstate(),"population":list(owner.population.items()),"generations":owner.generations,"first":owner.first,"lifecycle":owner.lifecycle,"suitability":owner.suitability,
 "pending":list(q.pending.items()),"route":{k:getattr(q,k) for k in ROUTE_FIELDS}}
def tupleize(x):return tuple(tupleize(v) for v in x) if type(x)is list else x
def restore(b,rec,checkpoint=None):
 r3,core,intake,strategy,arrival,online,mutator,controls,sources,desc,kb,r3raw,coreraw,straw=b
 s=intake.build_from_receipt(r3raw,coreraw,sources,desc,rec,intake.dig(rec),rec['binding'])
 o=online.Online(arrival,r3,strategy,s,straw,kb,mutator,coreraw)
 if checkpoint is None:return o
 c=checkpoint;need(c['scope']==o.route.scope and c['receipt']==s.receipt,'CHECKPOINT_SCOPE')
 s._records=dict(c['records']);s._cal=dict(c['cal']);s._recipes=copy.deepcopy(c['recipes']);s._lineage=copy.deepcopy(c['lineage'])
 o.rng.setstate(tupleize(c['rng']));o.population=dict(copy.deepcopy(c['population']));o.generations=copy.deepcopy(c['generations']);o.first=c['first'];o.lifecycle=copy.deepcopy(c['lifecycle']);o.suitability=copy.deepcopy(c['suitability'])
 o.route.pending=dict(copy.deepcopy(c['pending']))
 for p in o.route.pending.values():
  a=p['lock']['plans'];p['lock']['plans']={k:a[k] for k in o.population if k in a}
  need(set(p['lock']['plans'])==set(a),'PLAN_ORDER')
 for k in ROUTE_FIELDS:setattr(o.route,k,copy.deepcopy(c['route'][k]))
 need(canon(pack(o,c['step'],c['operation']))==canon(c),'RESTORE_PARITY')
 return o
def advance(b,step,prev=None,owner=None):
 need(type(step)is int and 0<=step<19,'STEP')
 need((step==0 and prev is None) or (step>0 and prev is not None and prev['step']==step-1),'PREDECESSOR')
 r3,core,intake,strategy,arrival,online,mutator,controls,sources,desc,kb,r3raw,coreraw,straw=b
 binding,rows=fixture(b);i=63+step
 if owner is None:owner=restore(b,receipt(b,binding,rows,64) if prev is None else prev['receipt'],prev)
 if step>0:
  z=receipt(b,binding,rows,i+1);owner.extend(intake,r3raw,coreraw,sources,desc,z,intake.dig(z),binding)
 w=rows[i];wall=w['commit_wall_ms']+5;mono=w['commit_mono_ns']+50
 op={}
 if i>=65:
  lock=owner.route.pending[i-2]['lock'];op['settlement']=owner.settle(lock,wall-(i<80),mono-(i<80))
 if i<80:op['decision']=owner.propose_and_lock(i,wall,mono,wall+1,mono+1)
 return owner,json.loads(canon(pack(owner,step,op)))
def baseline():
 b=bundle();r3,core,intake,strategy,arrival,online,mutator,controls,sources,desc,kb,r3raw,coreraw,straw=b
 result=controls.run(r3,coreraw,r3raw,sources,desc,intake,strategy,arrival,online,kb,straw,mutator)
 need(dig(result)=='5d9d9a961ad581158953333c5a5b287ad4156e8e3e7cd882d75be31086ebc418','PRIOR_CANONICAL')
 first=None;owner=None;hashes=[];restored=None
 for i in range(19):
  owner,a=advance(b,i,first,owner)
  _,c=advance(b,i,restored)
  need(canon(a)==canon(c),'COLD_RESTORE_PARITY:'+str(i)+':'+str([k for k in a if canon(a[k])!=canon(c[k])]))
  hashes.append(dig(c));first=a;restored=c
 need(len(owner.route.history)==76 and len(owner.population)==8 and not owner.route.pending,'FINAL_PARITY')
 return hashes
if __name__=='__main__':print(json.dumps(baseline()))
