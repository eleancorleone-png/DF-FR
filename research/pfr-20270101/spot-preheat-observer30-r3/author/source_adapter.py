"""Single predeclared lane admission over current PFR source. No new network.
Only market-independent source custody metadata is evaluated in this module.
"""
import os,sys,json,time,hashlib,fcntl,stat,subprocess,sqlite3,importlib.util
from pathlib import Path
H=Path.home();R=Path(__file__).resolve().parent
SOURCE=H/'df-fr-pfr-spot-preheat-resident-20270101-private-r3'
COMBINED=SOURCE/'combined.py';READINESS=SOURCE/'readiness.py'
SOURCE_PIN='14f733f33f3ea3ad72ed3a31833bcc6388a351e7a6fa854a1b3332f712d84ed8'
READY_PIN='e7b7bf84cd65ac36471546634fbd414dd0df6cecf1f3cd9cf720c34ea1b62c96'
SERVICE='df-fr-pfr-spot-preheat-resident-r3-20270101.service'
SOURCE_PY=H/'df-fr-wide-shadow-synthetic-20261229-private/readside-r1/venv/bin/python'
LANE_INDEX=0;LANE=SOURCE/'lane-000';MIN_RUNWAY_NS=1980*10**9
def need(v,m):
 if not v:raise ValueError(m)
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def module(name,p,d):
 need(p.is_file() and not p.is_symlink() and h(p)==d,'SOURCE_CODE')
 spec=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
def modules():
 c=module('pfr_pinned_combined',COMBINED,SOURCE_PIN)
 old=sys.modules.get('combined');sys.modules['combined']=c
 try:r=module('pfr_pinned_readiness',READINESS,READY_PIN)
 finally:
  if old is None:sys.modules.pop('combined',None)
  else:sys.modules['combined']=old
 return c,r
def historical_binding(c):
 # Immutable metadata/run authority only. This does not claim current clock,
 # active source, executable price or market eligibility.
 cfg=c.private(SOURCE/'batch-prelock.private.json')
 syms=cfg['symbols'];need(type(syms)is list and len(syms)==len(set(syms))==30 and all(type(x)is str and c.VALID.fullmatch(x) for x in syms),'SOURCE_DOMAIN')
 raw=c.private_bytes(SOURCE/'metadata.private.json')
 need(hashlib.sha256(raw).hexdigest()==cfg['private_catalog_sha'] and cfg['source_code_pins']==c.source_pins() and cfg['author_code_sha256']==SOURCE_PIN,'SOURCE_PRIVATE_PINS')
 need(c.private(SOURCE/'directory-authorized.json')==c.auth(c.DIRECTORY_SCOPE),'SOURCE_AUTH')
 a=c.private(SOURCE/'directory-attempt.json');need(type(a.get('requests_reserved'))is int and a=={'requests_reserved':1,'scope':c.DIRECTORY_SCOPE},'SOURCE_AUTH')
 z=c.private(SOURCE/'directory-technical.json');need(z=={'status':'PASS_BATCH_DIRECTORY_PRELOCK_ONLY','requests':1,'eligible_metadata':cfg['eligible_metadata'],'selected':30,'rank':'UNKNOWN','market_values_output':0,'connections':0,'real_orders':0} and all(type(z.get(k))is int for k in ('requests','eligible_metadata','selected','market_values_output','connections','real_orders')),'SOURCE_AUTH')
 need(c.private(SOURCE/'run-authorized.json')=={**c.auth(c.RUN_SCOPE),'selected_count':30,'prelock_private_sha':h(SOURCE/'batch-prelock.private.json')},'SOURCE_AUTH')
 a=c.private(SOURCE/'run-attempt.json');need(type(a.get('connections_reserved'))is int and type(a.get('retries'))is int and a=={'connections_reserved':1,'retries':0,'scope':c.RUN_SCOPE},'SOURCE_AUTH')
 sym=syms[LANE_INDEX];url=c.WS+'/'.join(q.lower()+'@kline_1m' for q in syms)
 src=url+'#lane='+sym;need(len(src)<=1024,'SOURCE_DOMAIN')
 return {'scope':c.SCOPE,'source':src,'identity':{'symbol':sym},'lane_index':LANE_INDEX},cfg
def service_witness():
 # Exact currently resident source invocation; no command parameters or IDs printed.
 raw=subprocess.check_output(['systemctl','--user','show',SERVICE,'-p','ActiveState','-p','SubState','-p','MainPID','-p','InvocationID','-p','ExecMainStartTimestampMonotonic','-p','FragmentPath','-p','Restart'],text=True,timeout=3)
 q=dict(x.split('=',1) for x in raw.splitlines());pid=int(q['MainPID']);start=int(q['ExecMainStartTimestampMonotonic'])*1000
 boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip();frag=Path(q['FragmentPath'])
 need(boot and q['ActiveState']=='active' and q['SubState']=='running' and q['Restart']=='no' and pid>0 and start>0 and q['InvocationID'] and q['InvocationID']!='0'*32 and frag==Path('/run/user')/str(os.getuid())/'systemd/transient'/SERVICE,'SOURCE_SERVICE_IDENTITY')
 args=Path('/proc',str(pid),'cmdline').read_bytes().split(b'\0')
 need(args==[os.fsencode(SOURCE_PY),b'-B',os.fsencode(COMBINED),b'run',b''],'SOURCE_PROCESS_CHANGED')
 return {'boot':boot,'pid':pid,'invocation':q['InvocationID'],'start_mono_ns':start,'fragment':str(frag)}
class SourceAuthority:
 def __init__(self):
  self.c,self.ready=modules();self.b,self.cfg=historical_binding(self.c)
  self.epoch=None;self.deadline=None
  self.seals={p:h(SOURCE/p) for p in ('batch-prelock.private.json','run-authorized.json','run-attempt.json','directory-authorized.json','directory-attempt.json','directory-technical.json')}
 def source_binding(self):return self.b
 def admit(self):
  c=self.c;r=self.ready;need(not (SOURCE/'run-technical.json').exists(),'SOURCE_HOLD')
  # Full original proof, live same boot, active lock, 50 witnessed contiguous,
  # effective lease and source uptime enough for the whole *short* pilot.
  c.host_guard();c.directory_proof(self.cfg,MIN_RUNWAY_NS);epoch=service_witness()
  need(epoch['boot']==self.cfg['boot'],'SOURCE_SESSION')
  j=c.load('pfr_pilot_readiness_journal',c.N/'journal_candidate.py');j.R=SOURCE;r.MIN_FUTURE_NS=MIN_RUNWAY_NS
  need(r.lane(j,LANE/'live.sqlite',self.b['source'])=='READY_50_PREHEAT_ONLY','SOURCE_NOT_READY_30')
  with j.opened(LANE/'live.sqlite','ro',source=self.b['source']) as db:
   db.execute('PRAGMA query_only=ON');db.execute('BEGIN')
   rows=db.execute("SELECT s.generation,s.segment,t.connected_mono FROM segments s JOIN sessions t ON s.generation=t.generation WHERE s.state='ACTIVE' AND t.state='ACTIVE'").fetchall()
   need(len(rows)==1,'SOURCE_SESSION');g,s,cn=rows[0]
   cut=time.monotonic_ns();need(epoch['start_mono_ns']<=cn<cut and cn+c.DURATION*10**9-cut>=MIN_RUNWAY_NS,'SOURCE_RUNWAY')
  need(service_witness()==epoch and c.remaining(self.cfg)>=MIN_RUNWAY_NS and self.ready.active_lock(LANE/'live.sqlite.writerlock') and not (SOURCE/'run-technical.json').exists(),'SOURCE_RUNWAY')
  self.epoch=epoch;self.deadline=cn+c.DURATION*10**9
  return epoch,g,s
 def guard(self,epoch,deadline):
  now=time.monotonic_ns();need(now<deadline and self.deadline is not None and now<self.deadline and self.c.remaining(self.cfg)>0,'EXPIRED')
  need(epoch==self.epoch==service_witness() and self.ready.active_lock(LANE/'live.sqlite.writerlock') and not (SOURCE/'run-technical.json').exists(),'SOURCE_PROCESS_CHANGED')
  need(all(h(SOURCE/p)==q for p,q in self.seals.items()) and h(COMBINED)==SOURCE_PIN,'SOURCE_PRIVATE_PINS')
  need(time.monotonic_ns()<deadline,'EXPIRED')
 def recheck_full_window(self,epoch,deadline,g,s):
  newer,ng,ns=self.admit()
  need(newer==epoch and (ng,ns)==(g,s) and self.deadline-deadline>=0 and self.c.remaining(self.cfg)>=deadline-time.monotonic_ns(),'SOURCE_RUNWAY')
 def service_witness(self):return service_witness()
