"""Synthetic-only adapter over pinned native consumer; no actual entrypoint."""
from pathlib import Path
import hashlib,types
HERE=Path(__file__).resolve().parent
OBSERVER=Path.home()/'df-fr-base-spot-observer-long-r1r2-20261231-private/observer.py'
OBS_SHA='515787b03b31d7ce3186843e9f9fadacb21ad28f7050d8d4966488771ca7e1e5'
POLICY_SHA='885e925d244814abe828457002a8ad8816d3b215b1d79a812d3b843d2ee72b2f'
def load(p,d):
 assert p.is_file() and not p.is_symlink() and p.resolve()==p
 raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()==d;return raw
def one(s,a,b):
 assert s.count(a)==1,a
 return s.replace(a,b,1)
def patch(raw):
 raw=one(raw,'ranks={};changes=[]','ranks={};changes=[];forecasts={}')
 raw=one(raw,"past=[x['movement'] for x in history if x['candidate_id']==cid and x['target']==target and (d:=distance(snap,s['snapshots'][str(x['origin'])])) is not None and d<=2]\n    v=strategy.estimate(env['economic']['step'],s['route']['weights'],target,past)",
 "past=[{'origin':x['origin'],'movement':x['movement']} for x in history if x['candidate_id']==cid and x['target'] is True and (d:=distance(snap,s['snapshots'][str(x['origin'])])) is not None and d<=2]\n    f=pfr.forecast(env['economic']['step'],s['route']['weights'],COST,i,past) if target is True else None\n    if f is not None:forecasts[cid]=f\n    v=None if f is None else (min(f['increment_vs_cash'],f['min_split_increment']),)")
 raw=one(raw,"lock['id']=dig(lock);s['pending'][str(i)]=lock","lock['pfr01_forecasts']=forecasts;lock['pfr01_policy']='PFR01_NATIVE_PROBABILITY_V1';lock['id']=dig(lock);s['pending'][str(i)]=lock")
 raw=one(raw,"receipt['settlement']={'lock_id':p['id']","receipt['settlement']={'pfr01_scores':{cid:pfr.score(f,i-2,movement) for cid,f in p['pfr01_forecasts'].items()},'lock_id':p['id']")
 return raw
def build(control=False):
 policy=types.ModuleType('pfr01_pinned_policy');exec(compile(load(HERE/'policy.py',POLICY_SHA),'pfr01-policy','exec'),policy.__dict__)
 raw=load(OBSERVER,OBS_SHA).decode()
 if not control:
  raw=one(raw,"m=types.ModuleType('pinned_minute_reference_consumer')","need(not actual,'SYNTHETIC_ONLY');raw=pfr_patch(raw);m=types.ModuleType('pinned_minute_reference_consumer');m.pfr=pfr_policy")
 # Only call pure pinned consumer build, never actual or source_module.
 m=types.ModuleType('pfr01_pinned_observer_author');m.__file__=str(OBSERVER);m.pfr_patch=patch;m.pfr_policy=policy
 exec(compile(raw,'pinned-observer-code','exec'),m.__dict__)
 return m.build_consumer(False)
