"""Reusable CM source-only binding to existing parameterized Kline parser and journal.
No actual source startup; synthetic binding only until local selected metadata approved.
"""
import sys,json,hashlib,importlib.util,time,os
from pathlib import Path
R=Path(__file__).resolve().parent;sys.dont_write_bytecode=True
OLD=R.parent/'df-fr-usdm-arrival-synthetic-20261229-private/usdm-service-r1/service.py'
PARSER=R.parent/'df-fr-usdm-parameterized-source-20261229-private/parameterized-parser.py'
PINS={OLD:'e71aea697d4e575a37273b9abf8add0389e4c28e720659a56dbf0bb5efcd4f47',PARSER:'f7b44eea4418b804c6660ae383a049110151671afae66ebcaac6e87a1da69ab6'}
def load(n,p):
 assert hashlib.sha256(p.read_bytes()).hexdigest()==PINS[p]
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def bind(symbol,root,scope):
 S=load('isolated_cm_source_only_journal',OLD)
 P=load('isolated_cm_parameterized_kline',PARSER)
 P.safe_json=S.P.safe_json;P.need=S.P.need;P.ContractError=S.P.ContractError
 def validate(wire,*args):
  o=S.P.safe_json(wire)
  S.P.need(type(o)is dict and ('st' not in o or type(o['st'])is int and o['st']==2),'CM_TYPE')
  # Existing parser validates numerical OHLC and event clocks only.
  # Raw v/q preserved; never interpret CM q as quote volume or v as base quantity.
  return P.validate(symbol,wire,*args)
 S.R=root;S.SOURCE='wss://dstream.binance.com/ws/'+symbol.lower()+'@kline_1m';S.J.R=root;S.J.SOURCE=S.SOURCE
 S.J.SCOPES=(scope,);S.J.validator=lambda:validate
 return S
if __name__=='__main__':
 os.umask(0o077);p=R/'synthetic-cm-kline';p.mkdir(mode=0o700);S=bind('SYNTHUSD_PERP',p,'SYNTHETIC_CONTROL');db=p/'synthetic.sqlite'
 S.J.init(db,'SYNTHETIC_CONTROL',20);N=0
 def ck(v):
  global N;assert v;N+=1
 def make(i,closed=True,st=2):
  t=1700000040000+i*60000
  return json.dumps({'e':'kline','s':'SYNTHUSD_PERP','E':t+59999,'st':st,'k':{'s':'SYNTHUSD_PERP','i':'1m','t':t,'T':t+59999,'x':closed,'o':'100','h':'103','l':'98','c':'101','v':'5','q':'0.5'}})
 def observe(w,i,**kw):return w.observe(make(i,**kw),time.time_ns(),time.monotonic_ns(),S.technical_consumer)
 with S.J.Writer(db,time.monotonic_ns(),time.time_ns(),time.time_ns()) as w:
  ck(observe(w,0,closed=False)['status']=='UNCLOSED_NOT_STORED')
  ck(observe(w,0)['status']=='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER')
  ck(observe(w,0)['status']=='REPLAY_NO_RECOMPUTE')
  ck(observe(w,2)['segment_started'])
  ck(observe(w,3,st=1)['status']=='HOLD_SOURCE_CONTRACT')
 with S.J.opened(db,'ro') as q:
  ck(q.execute('select count(*),count(witness_mono),count(distinct segment) from observations').fetchone()==(2,2,2))
  ck(q.execute('pragma quick_check').fetchone()==('ok',))
 print(json.dumps({'status':'PASS_CM_KLINE_PINNED_SHARED_JOURNAL_SYNTHETIC_ONLY','checks':N,'source_rows':2,'commit_witnesses':2,'market_requests':0,'external_connections':0,'economic_values_output':0,'market_values_output':0,'real_orders':0,'live_source':'NOT_CONNECTED','volume_economics':'NOT_EVALUATED'},sort_keys=True))

