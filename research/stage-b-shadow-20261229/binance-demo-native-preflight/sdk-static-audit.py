"""Static audit of downloaded official public SDK wheels, not installed."""
import zipfile,ast,hashlib,json
from pathlib import Path
R=Path(__file__).resolve().parent
s=R/'wheelhouse/binance_sdk_spot-15.1.0-py3-none-any.whl'
c=R/'wheelhouse/binance_common-4.11.1-py3-none-any.whl'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(s)=='dbc9a765aa327c5d35348c370421f68593748e4e617f9bbc3d7dfc53467dd6a8'
assert sha(c)=='9cb591ade57d084b10b2f57889d4aad8ff1d163af8b897446577ddb143c42170'
with zipfile.ZipFile(c) as z:
 t=z.read('binance_common/utils.py').decode()
 conf=z.read('binance_common/configuration.py').decode()
a=ast.parse(t)
calls=[x for x in ast.walk(a) if isinstance(x,ast.Call) and isinstance(x.func,ast.Attribute) and x.func.attr=='request' and isinstance(x.func.value,ast.Name) and x.func.value.id=='session']
assert len(calls)==1 and 'allow_redirects' not in {x.arg for x in calls[0].keywords}
assert 'logging.warning(' in t and '({e})' in t and 'error_message=data.get("msg")' in t
assert 'retries: int = 3' in conf and 'proxy:' in conf and 'base_path:' in conf
out={'status':'HOLD_OFFICIAL_SDK_DIRECT_SENSITIVE_TRANSPORT','sdk_version':'15.1.0','common_version':'4.11.1','sdk_downloaded':True,'sdk_installed':False,'sdk_default_redirect_not_overridden':True,'sdk_error_payload_or_exception_logging_possible':True,'sdk_default_retries_nonzero':True,'private_session_injection_not_implemented':True,'recommended_transport':'FIXED_REQUESTS_BOUNDARY_CANDIDATE_ONLY','market_requests':0,'credential_reads':0,'real_orders':0}
with (R/'sdk-static-audit-technical.json').open('x') as f:json.dump(out,f,sort_keys=True);f.write('\n')
print(json.dumps(out,sort_keys=True))
