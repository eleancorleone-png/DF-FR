"""Minimal first-live admission computation; dynamic source verified by fixed local loader.
The actual source verifier is intentionally disabled until independent pins sealed.
No generic caller-supplied receipt; no future market source or new scheduler.
"""
import json,time,hashlib,sys
from pathlib import Path
import prepare,source_verifier_r4r1 as source_verifier,dual
OLD=Path('/home/northstarlab/df-fr-online-durable-20261230-private')
sys.path.insert(0,str(OLD));import checkpoint as cp
def need(v,e):
 if not v:raise ValueError(e)
def bundle():
 b=list(cp.bundle());b[2]=dual.build_module((OLD/'intake.py').read_text());b[4]=prepare.build_prepare_route((OLD/'arrival.py').read_text());return tuple(b)
def compute_first(receipt,expected_pin,binding,decision_wall_ms,decision_mono_ns):
 dual.validate_receipt(receipt,expected_pin,binding)
 need(len(receipt['live'])==1,'FIRST_LIVE_ONLY')
 b=bundle();owner=cp.restore(b,receipt)
 i=len(receipt['history']['rows']);out=prepare.prepare(owner,i,decision_wall_ms,decision_mono_ns)
 need(not owner.route.history and list(owner.route.session._records)==[i],'HISTORY_NOT_DECISION')
 return json.loads(cp.canon(cp.pack(owner,0,{"decision":out})))
def compute_verified_actual(decision_wall_ms,decision_mono_ns):
 receipt,pin,binding=source_verifier.verify_actual_first()
 return compute_first(receipt,pin,binding,decision_wall_ms,decision_mono_ns)
def continuation_preflight(checkpoint,receipt,expected_pin,binding):
 # Future source authority must first return trusted next receipt; no live source appended here.
 dual.validate_receipt(receipt,expected_pin,binding)
 old=checkpoint['receipt'];need(old['binding']==binding and old['history']==receipt['history'] and receipt['live'][:-1]==old['live'] and len(receipt['live'])==len(old['live'])+1,'STRICT_NEXT_PREFIX')
 need(all(x['lock']['native_persistence']=='DURABLY_PREPARED_POSTCOMMIT_WITNESSED' for _,x in checkpoint['pending']),'UNFINALIZED_PREDECESSOR')
 b=bundle();owner=cp.restore(b,old,checkpoint);owner.extend(b[2],b[11],b[12],b[8],b[9],receipt,expected_pin,binding)
 return owner
