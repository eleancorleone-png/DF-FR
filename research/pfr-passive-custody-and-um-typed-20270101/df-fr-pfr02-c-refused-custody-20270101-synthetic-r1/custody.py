"""Synthetic-only passive/native same-row custody seam using pinned O.persist.
No actual database path, actual source, request, worker or launch.
"""
import copy,hashlib,types,json,sys,sqlite3,contextlib,time
from pathlib import Path
H=Path.home();ROOT=Path(__file__).resolve().parent
OBS=H/'df-fr-pfr-spot-preheat-observer30-20270101-r3-private/observer.py'
OPIN='52bfe9681709c30d62301b892ba9af160fb5cd278ee8f27060fc0b9b774dd128'
PASS=H/'df-fr-pfr02-c-refused-prospective-20270101-synthetic-r2/passive.py'
PPIN='3b2faae53b9a4e1052a116a2af2d72e23bb03855f6aa4c5f3d47f5184cccb00f'
SCHEMA='PFR02_C_PASSIVE_NATIVE_SAME_ROW_SYNTHETIC_V1'
def need(x):
 if not x:raise ValueError('CUSTODY_HOLD')
def mod(p,h):
 need(p.resolve()==p and p.is_file() and not p.is_symlink())
 b=p.read_bytes();need(hashlib.sha256(b).hexdigest()==h)
 m=types.ModuleType('custody_'+p.stem);m.__file__=str(p);exec(compile(b,str(p),'exec'),m.__dict__);return m
def build():
 o=mod(OBS,OPIN);p=mod(PASS,PPIN);native=o.build_consumer(False);return o,p,native
def guarded_db(db):
 need(type(db)is Path or isinstance(db,Path))
 need(db.is_absolute() and db.resolve()==db and ROOT in db.parents and db.name=='native.sqlite')
 need(db.parent.name.startswith('synthetic-custody-'))
def rec(db,o,i):
 guarded_db(db)
 with contextlib.closing(o.connect(db,'ro')) as q:
  q.execute('BEGIN')
  z=q.execute('SELECT i,source_index,source_receive,source_witness,source_seq,state,receipt,witness,witness_done FROM commits WHERE i=?',(i,)).fetchone()
  q.rollback()
 need(z is not None and z[0]==i and all(type(x)is int and x>0 for x in (*z[:5],z[7],z[8])) and z[2]<z[3]<z[7]<z[8])
 state=o.obj(z[5]);receipt=o.obj(z[6])
 need(state['schema']==receipt['schema']==SCHEMA and receipt['record_index']==i and receipt['source_item']['source_index']==z[1] and receipt['source_item']['seq']==z[4] and receipt['source_item']['witness']==z[3] and receipt['event']['received_mono_ns']==z[2] and receipt['event']['record_index']==i)
 need(state['native']['source']==receipt['event']['source'] and state['native']['session']==receipt['event']['session_id'])
 need(receipt['native']['decision']['lock']['id']==receipt['passive']['plan']['native_lock_id'] and state['passive']['pending'].get(str(i))==receipt['passive']['plan'])
 return z,state,receipt
def tick(native,e):
 # Deterministic synthetic clock; production clock and source handling are
 # separate. Actual O.persist uses real local monotonic fsync witnesses.
 native.time=types.SimpleNamespace(monotonic_ns=lambda:e['received_mono_ns']+5)
def first_native(o,native,preheat,item,cut):
 boot=o.fresh_bootstrap(preheat,item,cut)
 class Capture:
  def __init__(self):self.prior49=None;self.event50=None
  def advance(self,state,e):
   tick(native,e)
   if e['record_index']==50:self.prior49=copy.deepcopy(state);self.event50=copy.deepcopy(e)
   return native.advance(state,e)
 c=Capture();out=o.warmup(c,boot)
 return out,c.prior49,c.event50
def context_from_row(db,o,origin):
 z,st,rr=rec(db,o,origin)
 if origin==50:
  prior=rr['warmup_prior49'];need(len(prior['rows'])==49)
 else:
  q,prev,pr=rec(db,o,origin-1);need(q[1]+1==z[1] and q[4]<z[4] and q[8]<z[2])
  prior=prev['native']
 return {'prior':prior,'current':st['native'],'receipt':rr['native'],'event':rr['event']},z
def commit(db,o,p,native,spec,item,*,preheat=None,cut=None):
 # No historical_context parameter: original decision context is read from
 # previous committed native row and historical row only. DB restricted to
 # this synthetic candidate directory, never an existing project DB.
 guarded_db(db);i=item['event']['record_index'];old=o.previous(db)
 if i==50:
  need(old is None and preheat is not None and type(cut)is int)
  out,prior,e=first_native(o,native,preheat,item,cut);pstate=None
 else:
  need(preheat is None and cut is None)
  o.check_source_step(item,old);q,st,rr=rec(db,o,i-1);need(q==old)
  prior=st['native'];pstate=st['passive'];e=dict(item['event']);e['prior_witness']=q[8]
  tick(native,e);out=native.advance(prior,e)
 # Canonical form is exact as persisted, same for resumed context.
 prior=o.obj(o.canon(prior)) if prior is not None else None
 current=o.obj(o.canon(out['state']));native_receipt=o.obj(o.canon(out['receipt']))
 context=None
 if i>=52:
  context,z=context_from_row(db,o,i-2)
  need(z[8]<old[2]<item['event']['received_mono_ns'])
 passive,pr=p.advance(pstate,spec,prior,current,native_receipt,e,native,historical_context=context)
 state={'schema':SCHEMA,'native':current,'passive':passive}
 receipt={'schema':SCHEMA,'record_index':i,'source_item':{k:item[k] for k in ('source_index','seq','witness')},'event':e,'native':native_receipt,'passive':pr,'warmup_prior49':prior if i==50 else None}
 # Exact existing native FULL SQLite row insert/readback + witness and final
 # completion record. Both plans are present in ONE state/receipt row.
 done=o.persist(db,item,state,receipt);z,st,rr=rec(db,o,i);need(z[8]==done and st==state and rr==receipt)
 return state,receipt
def cold_replay(db,o,p,native,spec,items,preheat,cut):
 """Separate synthetic fixture is the independent source authority.
 Recompute prefix in recorded witness order, never trust passive plan or
 historical native state from DB to authorize itself.
 """
 guarded_db(db);native_state=None;passive=None;hist={};previous=None
 for item in items:
  i=item['event']['record_index'];z,stored,rr=rec(db,o,i)
  need(z[:5]==(i,item['source_index'],item['event']['received_mono_ns'],item['witness'],item['seq']))
  if i==50:out,prior,e=first_native(o,native,preheat,item,cut)
  else:
   need(previous is not None and previous[8]<z[2] and previous[1]+1==z[1] and previous[4]<z[4])
   prior=native_state;e=dict(item['event']);e['prior_witness']=previous[8];tick(native,e);out=native.advance(prior,e)
  prior=o.obj(o.canon(prior)) if prior is not None else None
  native_state=o.obj(o.canon(out['state']));nr=o.obj(o.canon(out['receipt']))
  context=hist.get(i-2);passive,pr=p.advance(passive,spec,prior,native_state,nr,e,native,historical_context=context)
  hist[i]={'prior':prior,'current':native_state,'receipt':nr,'event':e}
  need(stored=={'schema':SCHEMA,'native':native_state,'passive':passive})
  want={'schema':SCHEMA,'record_index':i,'source_item':{k:item[k] for k in ('source_index','seq','witness')},'event':e,'native':nr,'passive':pr,'warmup_prior49':prior if i==50 else None}
  need(rr==want);previous=z
 # No silently omitted suffix or duplicate rows.
 with contextlib.closing(o.connect(db,'ro')) as q:need(q.execute('SELECT count(*) FROM commits').fetchone()==(len(items),))
 return p.summary(passive)
