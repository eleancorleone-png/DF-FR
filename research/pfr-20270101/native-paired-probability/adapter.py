"""Future-only synthetic integration with immutable parent and native policy."""
from pathlib import Path
import hashlib,types,sys
HERE=Path(__file__).resolve().parent
H=Path.home()
PARENT=H/'df-fr-pfr-spot-preheat-observer30-20270101-r3-private/observer.py'
POLICY=H/'df-fr-pfr01-native-probability-20270101/policy.py'
PINS={PARENT:'52bfe9681709c30d62301b892ba9af160fb5cd278ee8f27060fc0b9b774dd128',POLICY:'885e925d244814abe828457002a8ad8816d3b215b1d79a812d3b843d2ee72b2f'}
def load(path):
 if not path.is_file() or path.is_symlink() or path.resolve()!=path:raise ValueError('PIN_PATH')
 s=path.read_bytes()
 if hashlib.sha256(s).hexdigest()!=PINS[path]:raise ValueError('PIN_BYTES')
 return s.decode()
def one(s,a,b):
 if s.count(a)!=1:raise ValueError('ANCHOR')
 return s.replace(a,b,1)
def patch(raw):
 raw=one(raw,"s['paired'],_=paired.witness_lock(s['paired'],i-1,p['id'],w,e['received_mono_ns'])","s['paired'],_=paired.witness_lock(s['paired'],i-1,p['id'],w,e['received_mono_ns'])\n   side.witness(s,i-1,p['id'],w,e['received_mono_ns'],dig)")
 raw=one(raw,"lock['id']=dig(lock);s['pending'][str(i)]=lock","lock['id']=dig(lock);s['pending'][str(i)]=lock\n  pl=side.prepare(s,lock,snap,history,env['economic']['step'],distance,pfr,paired,dig)")
 raw=one(raw,"s['rng']=rng.getstate()","receipt['decision']['pfr01']=copy.deepcopy(pl)\n  s['rng']=rng.getstate()")
 raw=one(raw," return {'state':s,'receipt':receipt}","  receipt['settlement']['pfr01']=side.settle(s,p,receipt['settlement'],start['available_ms'],e['received_mono_ns'],step,pfr,paired,dig)\n return {'state':s,'receipt':receipt}")
 return raw
def observer():
 m=types.ModuleType('future_observer_parent');m.__file__=str(PARENT)
 exec(compile(load(PARENT),'pinned-r3-observer','exec'),m.__dict__)
 return m
def consumer(max_bars=79):
 if max_bars not in (79,120):raise ValueError('SYNTHETIC_BOUND')
 import sidecar
 pol=types.ModuleType('pinned_pfr01_policy');exec(compile(load(POLICY),'pinned-pfr-policy','exec'),pol.__dict__)
 src=load(PARENT)
 src=one(src,"m=types.ModuleType('pinned_minute_reference_consumer')","need(not actual,'SYNTHETIC_ONLY');raw=patch(raw);m=types.ModuleType('pinned_minute_reference_consumer');m.side=side;m.pfr=pol")
 m=types.ModuleType('future_paired_observer');m.__file__=str(PARENT);m.patch=patch;m.side=sidecar;m.pol=pol
 exec(compile(src,'pinned-r3-observer-synthetic-pfr','exec'),m.__dict__)
 m.MAX_REFERENCE_BARS=max_bars
 return m.build_consumer(False)
