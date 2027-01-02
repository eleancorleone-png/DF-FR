import host as H,os,json,time,hashlib,copy
from pathlib import Path
n=0
def ck(v):
 global n
 assert v;n+=1
def hold(f):
 try:f()
 except ValueError:ck(True)
 else:raise AssertionError('false accept')
root=H.R/'fixture-r3';root.mkdir(mode=0o700);H.SOURCE=root/'source';H.DIR=root/'dir';H.SOURCE.mkdir(mode=0o700);H.DIR.mkdir(mode=0o700);H.boot=lambda:'fixture';
def write(p,z):p.write_text(json.dumps(z,sort_keys=True));p.chmod(0o600);return H.sha(p)
src='wss://fstream.binance.com/market/ws/synaltusdt@kline_1m'; c={'source':src,'market_id':'fixture-market','identity':{'symbol':'SYNALTUSDT','base_asset':'SYNALT'}};p=H.DIR/'batch-prelock.private.json';ph=write(p,{'configs':[c,{'dummy':'fixture'}]});a={'observed':{'boot':'fixture','source':src,'namespace':str(H.SOURCE),'market_id':c['market_id'],'local_pins':{'admission.py':H.ADMISSION_PIN,'resident.py':H.RESIDENT_PIN,'stage_driver.py':H.DRIVER_PIN,'shared_um.py':H.S_PIN},'directory_proof_pins':{'batch-prelock.private.json':ph}}};d={'boot':'fixture','source':src,'symbol':'SYNALTUSDT'};ap=H.SOURCE/'source-authorized.private.json'
class U:
 def validate_descriptor(self,*args):pass
u=U();
def invoke(x):d['namespace']=write(ap,x);return H.source_identity(u,d)
ck(invoke(a)==(c,ph))
for k in ('admission.py','resident.py','stage_driver.py','shared_um.py'):
 bad=copy.deepcopy(a);bad['observed']['local_pins'][k]='incorrect';hold(lambda:invoke(bad))
bad=copy.deepcopy(a);bad['observed']['namespace']='wrong';hold(lambda:invoke(bad));bad=copy.deepcopy(a);bad['observed']['directory_proof_pins']['batch-prelock.private.json']='incorrect';hold(lambda:invoke(bad));invoke(a)
now=time.monotonic_ns();d['lease_end_ns']=now+1000*10**9;t=now-1;u=now+100*10**9;mode=H.MODES[0];trial=H.trial_identity(d,c,ph,'fixture-model',mode,t,u);q=H.auth_expected(d,c,ph,'fixture-model',mode,trial,t,u);H.auth(q,d,c,ph,'fixture-model',now);ck(True)
for k in ('shared_reader_sha256','shared_resident_sha256','shared_driver_sha256','shared_admission_sha256'):hold(lambda:H.auth(dict(q,**{k:'incorrect'}),d,c,ph,'fixture-model',now))
print('R3_REPIN_INDEPENDENT_PASS',n,'ACTUAL_DB=0 NETWORK=0 ORDERS=0')
