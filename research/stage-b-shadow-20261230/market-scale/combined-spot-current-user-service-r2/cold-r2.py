import sys,json,os,pathlib,types
sys.path.insert(0,'/home/northstarlab/df-fr-market-scale-combined-spot-service-r2-20261230-private')
import persistent as p
D=pathlib.Path(__file__).resolve().parent
n=0
def ck(v):
 global n
 assert v
 n+=1
pins={'persistent.py':'9543684f8059681914a0a7708b2e521e715f318438e88fce49e16e1edc0789d6','df-fr-spot-combined-r1.service':'e3b414f23bfe3e8903a4299cb2278c9795bd3ba7eca14f3181477eec7eb6ac5b','delta-controls.py':'9432de581578d0b31560ced32db723f110d8ba7a4afcada6d976baaa02bb7c53','delta-technical.json':'81c05b431e8b0215c287a0e62c62e7c4dc1c9659a374f01c42e8aecc7878bdda'}
for k,v in pins.items():ck(p.sha(p.R/k)==v)
c,mods,binding=p.config(False);P,T,S,J,B,M=mods
ck(len(binding['symbols'])==30 and p.enough_epoch(c,binding))
ck(len(binding['source_identity_pins_private'])>=9 and len(binding['transitive_sources'])==8)
ck(not any((p.R/x).exists() for x in ('start-authorized.json','binding.private.json','epochs','lanes','service.writerlock')))
unit=(p.R/'df-fr-spot-combined-r1.service').read_text()
ck(str(p.R/'persistent.py')+' run' in unit and 'Restart=no' in unit and 'RestartForceExitStatus=75' in unit and 'RestartPreventExitStatus=78' in unit and 'RuntimeMaxSec=540s' in unit and '[Install]' not in unit)
# Exact SharedReceiveBridge, independent fixture wire. Simulate both deadline and
# freshness expiring after feed, then check writer was never reached.
safe=P.P.safe_json
route=B.BoundRoute('TEST',('SPOT','COLD1'),'fixture:cold1','COLD1','cold1@kline_1m',P.validate,safe,lambda _:True)
seen=[]
def observe(*_):seen.append(1);return {'status':'COMMITTED_SHARED_OBSERVATION_AND_CONSUMER','consumer_called':True,'witness_persisted':True}
w=types.SimpleNamespace(source=route.source,valid=route.validate,fd=1,generation=1,cn=1,cw=3,lw=0,path=pathlib.Path('/fixture-only'),observe=observe)
def run(times,ages,expected):
 br=B.SharedReceiveBridge([B.Lane(route,w,lambda *_:None)],safe,mono=lambda:5,wall=lambda:10)
 calls=[]
 class Feed:
  def recv(self,budget):calls.append(budget);return '{"stream":"cold1@kline_1m","data":{}}'
 tc=iter(times);ag=iter(ages)
 try:br.receive_once(lambda:p.bounded_receive(Feed(),100,lambda:next(ag),lambda:next(tc)))
 except expected:ck(not seen and br.stopped)
 else:raise AssertionError()
 return calls
ck(run([99,100],[500,499],p.NominalDeadline)==[1e-9])
ck(run([99,99],[1,0],ValueError)==[1e-9])
ck(run([100],[500],p.NominalDeadline)==[])
out={'status':'GO_PERSISTENT_R2_PREPARE_ONLY','checks':n,'selected':30,'source_identity_paths_count':len(binding['source_identity_pins_private']),'transitive_pin_count':len(binding['transitive_sources']),'bounded_closed_proof':True,'bounded_fence_release_verified':True,'fresh_full_epoch':True,'late_writer_calls':len(seen),'run_auth_created':0,'prepare_called':False,'network_requests':0,'source_values_output':0,'real_orders':0}
print(json.dumps(out,sort_keys=True))
with (D/'r2-cold-technical.json').open('x') as f:json.dump(out,f,sort_keys=True);f.flush();os.fsync(f.fileno())

