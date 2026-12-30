import sys,pathlib,json,os,urllib.request
sys.path.insert(0,'/home/northstarlab/df-fr-market-scale-um-combined-bounded-20261230-private')
import bounded as z
D=pathlib.Path(__file__).resolve().parent;n=0
def ck(v):
 global n
 assert v
 n+=1
ck(z.sha(z.R/'bounded.py')=='0794e0bf27de03a28a4105cbb76bfbb7bda2059006424bac1400c757dba28715')
d,u,p,s,S,P,j,B,t,cfg,a,b,us,cs,old=z.verify()
sym=[q['identity']['symbol'] for q in cfg]
ck(len(sym)==len(set(sym))==10 and all(q in us and q not in cs for q in sym))
ck(all(not (P.ROOT/'source-fences'/(q+'.lock')).exists() for q in sym))
ck(not urllib.request.getproxies() and s.websocket.__version__=='1.9.2')
url=u.UM_WS+'/'.join(q.lower()+'@kline_1m' for q in sym)
ck(u.UM_WS=='wss://fstream.binance.com/market/stream?streams=' and all(len(url+'#lane='+q)<=1024 for q in sym))
ck(not any((z.R/x).exists() for x in ('start-authorized.json','run-attempt.json','technical.json','lane-000')))
ck(z.guard_fields({'s':'COLD'},'COLD') and z.guard_fields({'s':'COLD','st':1},'COLD') and not z.guard_fields({'s':'COLD','st':True},'COLD') and not z.guard_fields({'s':'COLD','st':2},'COLD'))
w=S.ControlWindow(('UM','MARKET'))
ck(all(w.allow(1,'CONTROL') for _ in range(9)) and not w.allow(1,'CONTROL') and w.allow(1,'PONG') and not w.allow(1,'PONG'))
class Feed:
 def recv(self,limit):return 'FIXTURE'
for values,expected in (([99,100],z.Deadline),([100],z.Deadline)):
 try:z.bounded_recv(Feed(),100,lambda:100,iter(values).__next__)
 except expected:ck(True)
 else:ck(False)
ck(s.technical_consumer(None,{'record_index':1,'session_id':'COLD'})['receipt']=={'record_index':1,'scope':'USDM_SOURCE_ONLY_NO_ECONOMICS'})
left=z.age_left(d,a,b)//10**9
out={'status':'GO_ONE_NEW_UM_BOUNDED_SOURCE_ONLY' if left>=260 else 'HOLD_METADATA_NOT_ENOUGH_WINDOW','checks':n,'selected':10,'fresh_remaining_seconds_floor':left,'all_source_fences_absent':True,'full_pair_exact':True,'network_requests_this_check':0,'source_values_output':0,'auth_created':0,'real_orders':0}
print(json.dumps(out,sort_keys=True))
with (D/'cold-technical.json').open('x') as f:json.dump(out,f,sort_keys=True);f.flush();os.fsync(f.fileno())

