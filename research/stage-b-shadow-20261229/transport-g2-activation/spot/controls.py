import os,json,socket,struct,types
from pathlib import Path
import service as S
from websocket import ABNF
R=Path(__file__).resolve().parent;N=0
def ck(x):
 global N;assert x;N+=1
def wire(i):
 t=1700000040000+i*60000
 return json.dumps({'e':'kline','s':'SOLUSDT','E':t+60000,'k':{'s':'SOLUSDT','i':'1m','x':True,'t':t,'T':t+59999,'o':'100','h':'103','l':'99','c':'101','v':'1','q':'101'}})
def connector(rows,policy=False):
 count=[0]
 def connect(url,**kwargs):
  ck(url==S.SOURCE and kwargs['redirect_limit']==0 and kwargs['sslopt']['check_hostname'])
  count[0]+=1;a,b=socket.socketpair();w=S.T.ObservedWebSocket();w.sock=a;w.connected=True;w.handshake_response=types.SimpleNamespace(status=101)
  for i in rows:
   f=ABNF.create_frame(wire(i),ABNF.OPCODE_TEXT);f.mask=0;b.sendall(f.format())
  if policy:
   f=ABNF.create_frame(struct.pack('!H',1008),ABNF.OPCODE_CLOSE);f.mask=0;b.sendall(f.format())
  b.close();return w
 return connect,count
def main():
 os.umask(0o077)
 ck(S.prior_check()['prior_cause']=='UNKNOWN')
 ck(not (R/'start-authorized.json').exists() and not (R/'live.sqlite').exists())
 ck(S.live()==78) # Absence of new explicit authorization cannot connect.
 d=R/'synthetic-recovery';d.mkdir(mode=0o700)
 c,n=connector(range(8));ck(S.run_generation(d,'SYNTHETIC_CONTROL',c)==75 and n[0]==1)
 q=S.J.status(d/'live.sqlite');ck(q['closed_unique_records']==q['persisted_commit_witnesses']==8 and q['segments']==1)
 c,n=connector([7,8],True);ck(S.run_generation(d,'SYNTHETIC_CONTROL',c)==78 and n[0]==1)
 q=S.J.status(d/'live.sqlite');ck(q['closed_unique_records']==q['persisted_commit_witnesses']==9 and q['segments']==2)
 with S.J.opened(d/'live.sqlite','ro') as db:
  a,b=[S.J.dec(x[0]) for x in db.execute('SELECT consumer_state FROM segments ORDER BY segment')]
  ck(a['reference_intervals']==1 and b['reference_intervals']==0)
 c,n=connector([]);ck(S.run_generation(d,'SYNTHETIC_CONTROL',c)==78 and n[0]==0)
 events=[json.loads(x) for x in (d/'transport-technical.jsonl').read_text().splitlines()]
 ck([x['category'] for x in events]==['ESTABLISHED_EOF_NO_CLOSE_FRAME','EXPLICIT_CLOSE_HOLD'])
 ck(S.private(d/'permanent-hold.json')['reason']=='EXPLICIT_CLOSE_HOLD')
 out={'status':'PASS_SOL_SPOT_RECOVERY_GENERATION_SYNTHETIC_ONLY','checks':N,'prior_bounded_cause':'UNKNOWN','prior_closed':37,'prior_witnesses':37,'new_authorization_present':False,'actual_market_connections':0,'external_network_connections':0,'raw_market_values_output':0,'economic_values_output':0,'data_hashes_output':0,'real_orders':0,'virtual_fills':0,'absolute_cross_clock_qualification':'HOLD','formal_qualification':'NOT_EVALUATED'}
 S.G.marker(R,'controls-technical.json',out);print(json.dumps(out,sort_keys=True))
if __name__=='__main__':main()
