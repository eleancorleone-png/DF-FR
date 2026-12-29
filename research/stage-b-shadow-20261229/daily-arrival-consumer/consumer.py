"""Isolated closed-day arrival reference; no networking or formal registry."""
import hashlib,importlib.util,json,os,fcntl,time
from pathlib import Path
from fractions import Fraction as F
from decimal import Decimal
R=Path(__file__).resolve().parent
DAY=86400000
def need(ok,msg):
 if not ok:raise ValueError(msg)
def loadmod(name,p):
 spec=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
core=loadmod('day_core',R/'daily-core.py')
K=Path.home()/'df-fr-ket-monthly-declared-profile-20261229-private/prepared-r5/actual-run/venv/lib/python3.12/site-packages/df_fr_runtime/faber_kernel.py'
kernel=loadmod('faber_fixed',K)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def store(p,x):
 b=json.dumps(x,sort_keys=True,separators=(',',':')).encode();tmp=p.with_name(p.name+'.temporary')
 with tmp.open('xb') as f:f.write(b);f.flush();os.fsync(f.fileno())
 os.link(tmp,p);tmp.unlink()
 fd=os.open(p.parent,os.O_DIRECTORY);os.fsync(fd);os.close(fd)
 need(p.read_bytes()==b,'READBACK')
def read(p):return json.loads(p.read_bytes())
def targets(sig):
 need(set(sig)=={'TV_ST10_3','DONCHIAN20'} and all(type(v)is int and v in (0,1) for v in sig.values()),'SIGNAL')
 return {'CASH':'0','RISK_QUARTER_LONG':'1/4',**{name+'_'+r:str(F(v)*F(r)) for name,v in sig.items() for r in ('1/4','1/8')}}
def initial(st,session,mono,phase):
 need(st['observed_count']==0 and st['warmup_count']==60 and st['last_open_ms']+DAY==st['binding']['warmup_end_exclusive_ms'],'WARMUP')
 need(phase in ('SYNTHETIC_OBSERVATION','ARRIVAL_REFERENCE_OBSERVATION') and type(mono)is int and mono>0,'SESSION')
 b=dict(st['binding']);b['observation_session_start_mono_ns']=mono
 return {'state':{**st,'binding':b},'session':session,'phase':phase,'start_mono_ns':mono,'index':0,'decision':None,'active':None,'accounts':{},'absolute_clock':'HOLD','formal_qualification':'NOT_EVALUATED'}
def step(s,e,session,rx,previous_commit):
 need(session==s['session'] and type(rx)is int and rx>previous_commit>=s['start_mono_ns'],'ARRIVAL_SESSION_OR_WITNESS')
 need(e['phase']==s['phase'] and e['received_mono_ns']==rx,'ARRIVAL_PHASE')
 st,rec=core.advance(s['state'],e)
 d=targets(rec['research_signals']);n=s['index']+1;price=F(e['ohlc'][3]);active=s['active'];accounts=dict(s['accounts']);intervals=0
 if active is not None:
  rr=[F(0),price/F(active['mark'])-1]
  for k,w0 in active['targets'].items():
   w=[1-F(w0),F(w0)]
   for fee in (F(0),F(25,10000)):
    key=k+'@'+str(fee);old=accounts.get(key,{'wealth':'1','drift':['1','0']})
    prev=list(map(F,old['drift']))
    turn=sum(abs(a-b) for a,b in zip(w,prev));gross=sum(a*b for a,b in zip(w,rr))
    net=(1-fee*turn)*(1+gross)-1
    # Existing Faber convention is net return = multiplicative hypothetical gross L1 cost.
    actual,t,dr=kernel.step(list(map(float,w)),list(map(float,prev)),list(map(float,rr)),float(fee))
    need(abs(actual-float(net))<1e-10 and abs(t-float(turn))<1e-10,'FABER_PARITY')
    weights=[w[i]*(1+rr[i])/(1+gross) for i in range(2)]
    need(all(abs(float(q)-v)<1e-10 for q,v in zip(weights,dr)),'DRIFT_PARITY')
    wealth=F(old['wealth'])*(1+net);need(wealth>0,'REFERENCE_WEALTH')
    need(all(max(q.numerator.bit_length(),q.denominator.bit_length())<=4096 for q in [wealth,*weights]),'PILOT_NUMERIC_CAPACITY')
    accounts[key]={'wealth':str(wealth),'drift':list(map(str,weights))}
    intervals+=1
 active=None if s['decision'] is None else {'mark':str(price),'targets':s['decision']}
 return {**s,'state':st,'index':n,'decision':d,'active':active,'accounts':accounts},intervals
def append(root,e,session,rx,now=time.monotonic_ns):
 # Single writer; atomic file and separate post-fsync witness. Interrupted prefix is retained HOLD.
 with (root/'writer.lock').open('a') as f:
  fcntl.flock(f,fcntl.LOCK_EX)
  init=read(root/'initial.private.json')
  records=sorted(root.glob('record-*.private.json'))
  commits=sorted(root.glob('commit-*.private.json'))
  need(len(records)==len(commits),'INTERRUPTED_UNWITNESSED_PREFIX')
  prev=init;witness=init['start_mono_ns']
  if records:
   last=read(records[-1]);wc=read(commits[-1]);need(last['new']['index']==len(records)==wc['index'],'CHAIN')
   prev=last['new'];witness=wc['post_fsync_mono_ns']
  updated,n=step(prev,e,session,rx,witness)
  i=updated['index'];r=root/f'record-{i:06}.private.json';c=root/f'commit-{i:06}.private.json'
  store(r,{'new':updated,'reference_account_intervals':n,'received_mono_ns':rx,'real_orders':0,'virtual_fills':False})
  after=now();need(after>rx,'POST_FSYNC_WITNESS')
  store(c,{'index':i,'post_fsync_mono_ns':after})
  return {'status':'PASS_LOCAL_DAILY_ARRIVAL_REFERENCE_ONLY','index':i,'reference_account_intervals':n,'real_orders':0,'virtual_fills':False,'absolute_clock':'HOLD'}
