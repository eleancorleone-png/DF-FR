import os,sys,json,time
from pathlib import Path
from dataclasses import replace
import controls as C
from direct import DirectRoute
J=C.J; J.R=Path(__file__).resolve().parent; n=0
def ck(v):
 global n
 assert v;n+=1
def hold(f):
 try:f()
 except Exception:ck(True)
 else:raise AssertionError('unexpected accept')
sym='SYNTESTUSDT'; stream=sym.lower()+'@kline_1m'; source='wss://fstream.binance.com/market/ws/'+stream
r=DirectRoute(('UM',sym),source,sym,stream,C.ns['validate'],C.ns['safe_json'])
root=J.R/'independent-fixture';root.mkdir(mode=0o700);db=root/'direct.sqlite';J.init(db,'SYNTHETIC_CONTROL',20,source=source)
T=1700000040000
raw=lambda t:{'e':'kline','E':t+60000,'s':sym,'st':1,'k':{'s':sym,'t':t,'T':t+59999,'i':'1m','x':True,'o':'101','h':'101','l':'101','c':'101','v':'1','q':'1'}}
rx=time.monotonic_ns(); cw=time.time_ns(); cn=rx-1; wire=json.dumps(raw(T))
row,strict=r.validate(wire,cw,rx,cw,cn,1,0);ck(row['wire_text']==wire and row['payload']==raw(T));
hold(lambda:r.validate(wire.replace('"st": 1','"st": 1, "st": 1'),cw,rx,cw,cn,1,0))
x=raw(T);x['k']['s']='OTHERUSDT';hold(lambda:r.validate(json.dumps(x),cw,rx,cw,cn,1,0))
hold(lambda:replace(r,symbol='BTCUSDT'));hold(lambda:replace(r,source=source+'#lane=bad'));hold(lambda:replace(r,parser=lambda *a:(dict(row,wire_text='REWRITTEN'),strict)).validate(wire,cw,rx,cw,cn,1,0));hold(lambda:replace(r,parser=lambda *a:(dict(row,combined_wire_text='FORGED'),strict)).validate(wire,cw,rx,cw,cn,1,0))
def advance(s,e):return {'state':{'count':1 if s is None else s['count']+1},'receipt':{'fixture':True}}
with r.writer(J,db,time.monotonic_ns(),time.time_ns(),0) as w:
 ck(w.observe(wire,time.time_ns(),time.monotonic_ns(),advance)['status']=='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER')
with r.writer(J,db,time.monotonic_ns(),time.time_ns(),0) as w:
 ck(w.observe(json.dumps(raw(T+60000)),time.time_ns(),time.monotonic_ns(),advance)['status']=='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER')
with J.opened(db,'ro',source=source) as q:
 ck(q.execute('select count(*),count(witness_mono) from observations').fetchone()==(2,2)); ck(q.execute('select count(distinct generation),count(distinct segment) from observations').fetchone()==(2,2)); ck(q.execute('pragma quick_check').fetchone()[0]=='ok')
def wrong():
 with J.opened(db,'ro',source=source+'?wrong=1'):pass
hold(wrong)
print('INDEPENDENT_DIRECT_PASS',n,'MARKET_READ=0 NETWORK=0 ORDERS=0')
