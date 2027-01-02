import copy,json,subprocess,sys
from pathlib import Path
import window as W
F=W.F
t=1700000000000
s='SYNTHETICNEWUSDT';cid='synthetic-contract';boot='synthetic-boot';clock='synthetic-clock'
def fact(ev,nb,wn,i):
    return {'scope':F.SCOPE,'symbol':s,'contract_id':cid,'boot':boot,'clock':clock,'segment':'one','event_ms':ev,'next_boundary_ms':nb,'witness_ns':wn,'fact_id':i}
p=F._history_plan(s,cid,boot,clock,fact(t-3000,t,1000,'pre'),fact(t+15000,t+28800000,2000,'post'),'new-scope','new-claim','synthetic-src',s.lower()+'@markPrice')
z=W.plan(p,prior_scope='old-scope',prior_symbol='SYNTHETICOLDUSDT')
n=0
def ck(v):
    global n
    assert v;n+=1
def hold(fn):
    try:fn()
    except (ValueError,TypeError,KeyError):ck(True)
    else:raise AssertionError('expected HOLD')
def strict(raw):
    def no_dupes(pairs):
        d={}
        for k,v in pairs:
            if k in d:raise ValueError('DUPLICATE')
            d[k]=v
        return d
    return json.loads(raw,object_pairs_hook=no_dupes)
def wire(x):
    return json.dumps(x).encode()
x={'symbol':s,'fundingTime':t,'fundingRate':'0.0001','markPrice':'100.1','rateType':'Regular'}
a=z['earliest_request_ns']
def receipt(raw,**changes):
    r={'scope':W.SCOPE,'plan_id':z['plan_id'],'boot':boot,'clock':clock,'requested_url':z['url'],'final_url':z['url'],'status':200,'complete':True,'request_start_ns':a,'receive_ns':a+10,'witness_ns':a+11,'raw_sha256':F.raw_digest(raw)}
    return {**r,**changes}
def parse(d,**rchanges):
    raw=wire(d)
    return W.parse(p,z,receipt(raw,**rchanges),raw,strict)
good=parse([x])
ck(z['url']!=p['url']);ck('startTime='+str(t-W.PAD_MS) in z['url']);ck('endTime='+str(t+W.PAD_MS) in z['url'])
ck(z['earliest_request_ns']==p['earliest_local_request_ns']+600*W.SECOND)
ck(good['wire']==x and good['net'] is None and good['actual_funding_payment']=='UNKNOWN' and good['position_at_boundary']=='UNKNOWN')
ck(parse([{**x,'fundingRate':'0'}])['actual_funding_payment']=='UNKNOWN')
for v in ([],[x,x],[x,{**x,'rateType':'Special'}],[{**x,'fundingTime':t+1}],[{**x,'symbol':'OTHERUSDT'}],[{**x,'rateType':'Special'}],[{**x,'fundingRate':0}],[{**x,'fundingRate':'NaN'}],[{**x,'fundingRate':'1'}],[{**x,'markPrice':'0'}],[{**x,'markPrice':'Infinity'}],[{k:v for k,v in x.items() if k!='markPrice'}],{'dummy':1}):
    hold(lambda:parse(v))
for rv in ({'request_start_ns':a-1},{'receive_ns':a+26*W.SECOND,'witness_ns':a+27*W.SECOND},{'witness_ns':z['expires_ns']},{'complete':False},{'status':403},{'final_url':p['url']},{'raw_sha256':'bad'},{'boot':'other'},{'plan_id':'bad'},{'request_start_ns':True}):
    hold(lambda:parse([x],**rv))
for changes in ({'requests_reserved':True},{'retries':1},{'actual_admission':'GO'},{'url':p['url']},{'earliest_request_ns':0}):
    hold(lambda:W.validate(p,{**z,**changes}))
hold(lambda:W.plan(p,prior_scope='new-scope',prior_symbol='OLD'))
hold(lambda:W.plan(p,prior_scope='old-scope',prior_symbol=s))
raw=b'[{"symbol":"A","symbol":"B"}]';hold(lambda:W.parse(p,z,receipt(raw),raw,strict))
ck(subprocess.run([sys.executable,'-B',str(Path(__file__).parent/'window.py')],capture_output=True).returncode==78)
print('PASS_WINDOWED_HISTORY_SOURCE_ONLY',n,'ACTUAL_NETWORK=0 ACTUAL_ORDERS=0')
