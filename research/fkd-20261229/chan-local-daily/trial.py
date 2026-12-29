"""Scoped daily Chan fractal interface, MIT upstream primitives; see upstream/LICENSE.
No full Chan interpretation; no data acquisition, orders, or economic scoring.
"""
import ast,hashlib,json,math,os,sys
from pathlib import Path
from dataclasses import dataclass
from typing import Generic,Iterable,List,Optional,Self,TypeVar,Union,overload
from enum import Enum,auto,IntEnum
import inspect,types
ROOT=Path(__file__).resolve().parent
PIN={"Combiner/KLine_Combiner.py":"41aee703c1e4c3b69e0555910650d9b9bc090ff0","Common/CEnum.py":"98c18418780c4c4803790127ca29b48929b4f53b","Common/cache.py":"f1f0a7b1daa37f7a92a8456aeb7cc5b600c3e0f5","Common/ChanException.py":"a4036d0a76c8615e5c920c2cae305699222ca3c8","LICENSE":"325b9224b5a8b6b91e4f059120d006476c1f834d"}
def need(v,m):
 if not v:raise ValueError(m)
def source(name):
 b=(ROOT/'upstream'/name).read_bytes();need(hashlib.sha1(b'blob '+str(len(b)).encode()+b'\x00'+b).hexdigest()==PIN[name],"UPSTREAM_PIN");return b
def classes(name,names,env):
 tree=ast.parse(source(name));nodes=[x for x in tree.body if isinstance(x,ast.ClassDef) and x.name in names]
 need({x.name for x in nodes}==set(names),"EXTRACTION");exec(compile(ast.Module(body=nodes,type_ignores=[]),name,'exec'),env)
@dataclass(frozen=True)
class Bar:
 time:int
 open:float
 high:float
 low:float
 close:float
def checkbar(b,last):
 need(type(b) is Bar and type(b.time) is int and b.time>last and all(type(x) in (int,float) and math.isfinite(x) and x>0 for x in (b.open,b.high,b.low,b.close)) and b.low<=min(b.open,b.close)<=max(b.open,b.close)<=b.high,"BAR_DOMAIN")
class CCombine_Item:
 # Deliberately narrow local adapter instead of importing multilevel Bi/Seg/metrics.
 def __init__(self,item):
  need(type(item) is Bar,"ONLY_BAR")
  self.time_begin=self.time_end=item.time;self.high=item.high;self.low=item.low
T=TypeVar('T');CKLine_Unit=Bar
env=globals().copy()
classes('Common/CEnum.py',{'KLINE_DIR','FX_TYPE'},env)
classes('Common/ChanException.py',{'ErrCode','CChanException'},env)
classes('Common/cache.py',{'make_cache'},env)
classes('Combiner/KLine_Combiner.py',{'CKLine_Combiner'},env)
source('LICENSE')
Comb=env['CKLine_Combiner'];D=env['KLINE_DIR'];FX=env['FX_TYPE']
def geom(a,b,c):
 return 'TOP' if b.high>max(a.high,c.high) and b.low>max(a.low,c.low) else 'BOTTOM' if b.high<min(a.high,c.high) and b.low<min(a.low,c.low) else 'UNKNOWN'
def describe(a,b,c):
 b.set_fx(FX.UNKNOWN);b.update_fx(a,c)
 need(b.fx.name==geom(a,b,c),"STRICT_GEOMETRY_ORACLE")
 return (b.time_begin,b.time_end,b.fx.name)
def baseline(raw):
 # raw three-bar high/low alone, and strict close breakout of prior 3 highs/lows.
 if len(raw)<3:return {"simple_pivot":"UNKNOWN","breakout":"UNKNOWN"}
 a,b,c=raw[-3:]
 pivot='TOP' if b.high>max(a.high,c.high) else 'BOTTOM' if b.low<min(a.low,c.low) else 'UNKNOWN'
 if len(raw)<4:br='UNKNOWN'
 else:
  old=raw[-4:-1];br='UP' if c.close>max(x.high for x in old) else 'DOWN' if c.close<min(x.low for x in old) else 'NONE'
 return {"simple_pivot":pivot,"breakout":br}
def replay(raw):
 merged=[];events=[];confirmed={};provisional=None;hist=[];seen=[]
 for b in raw:
  checkbar(b,seen[-1].time if seen else -1);seen.append(b)
  if not merged:merged.append(Comb(b,D.UP))
  else:
   dr=merged[-1].try_add(b,skip_update_input=True)
   if dr!=D.COMBINE:
    need(dr in (D.UP,D.DOWN),"DIR");merged.append(Comb(b,dr))
    # A newly separate bar seals right effective bar of preceding triple.
    if len(merged)>=4:
     x=describe(*merged[-4:-1])
     if x[2]!='UNKNOWN':
      key=x[:2];need(key not in confirmed,"DUPLICATE_CONFIRMED")
      confirmed[key]=(b.time,x[2]);events.append({"kind":"RIGHT_BAR_SEALED","center":list(key),"at":b.time,"type":x[2]})
  # tail triple may change while its right bar remains open to inclusion.
  p=describe(*merged[-3:]) if len(merged)>=3 else None
  if p!=provisional:
   if provisional is not None and provisional[2]!='UNKNOWN' and provisional[:2] not in confirmed:
    events.append({"kind":"PROVISIONAL_RETRACT_OR_REPLACE","center":list(provisional[:2]),"at":b.time,"type":provisional[2]})
   if p is not None and p[2]!='UNKNOWN':events.append({"kind":"FIRST_VISIBLE_OR_UPDATED","center":list(p[:2]),"at":b.time,"type":p[2]})
  provisional=p
  hist.append({"time":b.time,"merged_count":len(merged),"tail":[merged[-1].low,merged[-1].high,merged[-1].time_begin,merged[-1].time_end],"provisional":p,"sealed":[[list(k),list(v)] for k,v in confirmed.items()],"baseline":baseline(seen)})
 return hist,events
def selftest():
 # Direction UP inclusion [2,5] + [3,4] -> [3,5], then strict top.
 # Right tail inclusion/replacement and DOWN merge are separate.
 ranges=[(1,3),(2,5),(3,4),(1,2),(1,1),(2,3),(4,5),(3,4),(1,2),(2,3)]
 raw=[Bar(i+1,(lo+hi)/2,hi,lo,(lo+hi)/2) for i,(lo,hi) in enumerate(ranges)]
 hist,events=replay(raw);checks=[]
 def ck(k,v):need(v,k);checks.append(k)
 ck("UP_CONTAINMENT_LITERAL",hist[2]["tail"]==[3,5,2,3])
 ck("RIGHT_FIRST_VISIBLE",any(e["kind"]=="FIRST_VISIBLE_OR_UPDATED" and e["at"]==4 and e["type"]=="TOP" for e in events))
 ck("RIGHT_SEALED_LATER",any(e["kind"]=="RIGHT_BAR_SEALED" and e["at"]==6 and e["type"]=="TOP" for e in events))
 ck("NO_BACKDATED_CONFIRMATION",all(e["at"]>e["center"][1] for e in events))
 for i in range(len(raw)):
  a,b=replay(raw[:i+1]);ck("PREFIX_"+str(i+1),a==hist[:i+1] and b==[e for e in events if e["at"]<=i+1])
 ck("BASELINE_FIELDS",all(set(x["baseline"])=={"simple_pivot","breakout"} for x in hist))
 def refuse(seq):
  try:replay(seq)
  except ValueError:return True
  return False
 ck("DUP_TIME_REFUSED",refuse([raw[0],raw[0]]))
 ck("OHLC_INVALID_REFUSED",refuse([Bar(1,2,3,1,4)]))
 ck("MISSING_HIGH_REFUSED",refuse([Bar(1,2,float('nan'),1,2)]))
 out={"status":"PASS_SCOPED_UPSTREAM_CHAN_STRICT_FRACTAL_SYNTHETIC","checks":checks,"count":len(checks),"source_material":"Exact upstream class AST, local Bar/Combine_Item shim, no full package import","upstream":PIN,"scope":"Daily/local inclusion and strict three-bar fractal; first visible vs right effective bar sealed separate, no Bi/segment/center, no economics.","real_rows":0,"economic_runs":0,"real_orders":0}
 p=ROOT/'receipt.json';p.open('x').write(json.dumps(out,sort_keys=True));print(json.dumps(out))
if __name__=='__main__':selftest()
