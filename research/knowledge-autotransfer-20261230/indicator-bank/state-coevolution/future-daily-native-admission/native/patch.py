import hashlib,json
from pathlib import Path
R=Path(__file__).resolve().parent;P=R/'candidate/src/df_fr_runtime'
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
BASE={"contract.py":"21e6af48dc7ae18e98ccf9c79fab1fd99c8a72784bdd87b289d4bfd2413fd775","research_experiment.py":"1507de74bcc781ae50e3b0fa8590fa8dbf22ec1026affc4e6a9dce3fea8c8c7c","batch_worker.py":"2caa3db1ca8e8f7fbc62355d12217dbef8c9123e08d200ed326287cc0c1dbada"}
assert all(h(P/n)==v for n,v in BASE.items())
# Important: prepare.py/bridge.py/dual.py/source_verifier.py are exact pinned source, path fixed.
codepins={n:h(R/n) for n in ("prepare.py","bridge.py","dual.py","source_verifier.py")}
s=(R/'wrapper-template.py').read_text().replace("RECEIPT_PIN",h(R/'synthetic-receipt.json')).replace("SOURCE_CODE_PINS",repr(codepins))
W=P/'daily_dynamic_prepare.py';W.write_text(s)
def once(s,a,b):
 assert s.count(a)==1,(a,s.count(a));return s.replace(a,b,1)
def edit(n,pairs):
 p=P/n;s=p.read_text()
 for a,b in pairs:s=once(s,a,b)
 p.write_text(s)
anchor="    if type(obj) is dict and obj.get('schema')=='df-fr/synthetic-virtual-match-fixture-spec/v0.1':\n"
edit('contract.py',[(anchor,"    if type(obj) is dict and obj.get('schema')=='df-fr/native-dynamic-daily-prepare/v0.1':\n        from .research_experiment import _verify_fixed_added_family\n        _verify_fixed_added_family('daily_dynamic_prepare.py')\n        from .daily_dynamic_prepare import parse_obj\n        return parse_obj(obj)\n"+anchor)])
edit('research_experiment.py',[('_FIXED_ADDED_FAMILIES = {','_FIXED_ADDED_FAMILIES = {"daily_dynamic_prepare.py":"'+h(W)+'",'),('def run(spec):\n','def run(spec):\n    if type(spec).__module__==__package__+".daily_dynamic_prepare":\n        _verify_fixed_added_family("daily_dynamic_prepare.py")\n        from .daily_dynamic_prepare import run as run_prepare\n        return run_prepare(spec)\n'),('def verified_receipt(spec,receipt):\n','def verified_receipt(spec,receipt):\n    if type(spec).__module__==__package__+".daily_dynamic_prepare":\n        _verify_fixed_added_family("daily_dynamic_prepare.py")\n        from .daily_dynamic_prepare import verified_receipt as verify_prepare\n        return verify_prepare(spec,receipt)\n')])
edit('batch_worker.py',[('def dependency(spec):\n','def dependency(spec):\n    if type(spec).__module__==__package__+".daily_dynamic_prepare":\n        try:\n            from .research_experiment import _verify_fixed_added_family\n            _verify_fixed_added_family("daily_dynamic_prepare.py")\n            from .daily_dynamic_prepare import pin\n            pin(); return None\n        except (ValueError,OSError):return "FIXED_RESEARCH_FAMILY_PIN_MISMATCH"\n')])
(R/'source-map.json').write_text(json.dumps({'base':BASE,'modified':{n:h(P/n) for n in BASE},'wrapper':h(W),'sealed_code':codepins,'synthetic_receipt':h(R/'synthetic-receipt.json')},sort_keys=True))
print('PATCHED_NATIVE_PREPARE_FAMILY')
