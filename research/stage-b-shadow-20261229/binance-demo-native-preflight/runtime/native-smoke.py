"""Native Windows pure mock import and request boundary smoke.
No call to win32cred.CredRead, no signer, no real transport.
"""
import os,sys,json,hashlib,logging,ssl
from pathlib import Path
R=Path(__file__).resolve().parent
dll=os.add_dll_directory(str(R/'packages'/'pywin32_system32'))
import requests,urllib3,win32cred
from requests.adapters import BaseAdapter,HTTPAdapter
from urllib3.util.retry import Retry
from requests import Response
import importlib.metadata as md
import receipts
logging.disable(logging.CRITICAL)
ALIAS='DF-FR-BINANCE-DEMO-HMAC';HOST='demo-api.binance.com';SCOPE='BINANCE_SPOT_DEMO_READ_ONLY'
PATHS={'/api/v3/time','/api/v3/account'}
N=0
def ck(x):
 global N
 if not x:raise ValueError('SYNTHETIC_CONTROL')
 N+=1
def base(path):
 if type(path) is not str or path not in PATHS:raise ValueError('SCOPE')
 return 'https://'+HOST+path
class MockProvider:
 synthetic_only=True
 def __init__(self,bad=False):self.calls=0;self.bad=bad
 def __call__(self,target,kind,flags=0):
  self.calls+=1
  ck(target==ALIAS and kind==win32cred.CRED_TYPE_GENERIC and flags==0)
  return {'TargetName':target if not self.bad else 'WRONG','Type':kind,'UserName':'FABRICATED_DEMO_KEY','CredentialBlob':'FABRICATED_DEMO_SECRET'.encode('utf-16-le')}
def credential_contract(mock,alias=ALIAS):
 # Not a live extractor. Reject every provider other than the mock.
 if type(mock) is not MockProvider or alias!=ALIAS:raise ValueError('SCOPE')
 q=mock(alias,win32cred.CRED_TYPE_GENERIC,0)
 if q['TargetName']!=ALIAS or q['Type']!=win32cred.CRED_TYPE_GENERIC or type(q['UserName']) is not str or type(q['CredentialBlob']) is not bytes:raise ValueError('MOCK_CREDENTIAL_SCOPE')
 return q['UserName'],q['CredentialBlob'].decode('utf-16-le')
class FakeAdapter(BaseAdapter):
 def __init__(self,status=200):super().__init__();self.calls=0;self.status=status
 def send(self,request,**kw):
  self.calls+=1
  ck(request.method=='GET' and request.url in {base(x) for x in PATHS})
  ck(kw.get('verify') is True and not kw.get('proxies') and kw.get('timeout')==(5,5))
  r=Response();r.status_code=self.status;r.url=request.url;r.request=request;r._content=b'{}'
  if self.status==302:r.headers['Location']='https://api.binance.com/api/v3/account'
  elif self.status==200:
   obj={'serverTime':123456789} if request.url.endswith('/time') else {'accountType':'SPOT','uid':1,'permissions':['SPOT'],'canTrade':False,'canDeposit':False,'canWithdraw':False,'updateTime':123456789,'balances':[{'asset':'SYNTH','free':'1.25','locked':'0'}]}
   r._content=json.dumps(obj).encode()
  else:r._content=b'{"msg":"FABRICATED_SENSITIVE_ERROR_SENTINEL"}'
  return r
 def close(self):pass
def synthetic_request(path,provider,status=200):
 # Only fake adapter can receive this explicit synthetic call.
 url=base(path);key=None
 if path=='/api/v3/account':key,_=credential_contract(provider)
 session=requests.Session();session.trust_env=False
 retry=Retry(total=0,connect=0,read=0,redirect=0,status=0,other=0,allowed_methods=frozenset({'GET'}))
 h=HTTPAdapter(max_retries=retry)
 ck(h.max_retries.total==h.max_retries.connect==h.max_retries.read==h.max_retries.redirect==h.max_retries.status==h.max_retries.other==0)
 session.mount('https://',h)
 fake=FakeAdapter(status);session.mount('https://'+HOST+'/',fake)
 try:
  response=session.get(url,headers={'X-MBX-APIKEY':key} if key else {},allow_redirects=False,proxies={},verify=True,timeout=(5,5))
  ck(fake.calls==1 and not response.history and response.url==url)
  if response.status_code!=200:return {'status':'HOLD_REMOTE_STATUS','mock_requests':fake.calls}
  transport={'scheme':'https','host':HOST,'method':'GET','path':path,'http_status':200,'redirect_count':0,'tls_verified':True,'scope':SCOPE}
  # Mock TLS flag proves contract shape only, NOT actual TLS.
  return {'status':'PASS_MOCK_RESPONSE','transport':transport,'body':response.json(),'mock_requests':fake.calls}
 except Exception:return {'status':'HOLD_LOCAL_OR_TRANSPORT','mock_requests':fake.calls}
 finally:session.close()
def main():
 ck(sys.platform=='win32' and sys.flags.isolated==1 and sys.flags.no_site==1)
 ck(callable(win32cred.CredRead) and win32cred.CRED_TYPE_GENERIC==1)
 ck(requests.__version__=='2.34.2' and urllib3.__version__=='2.8.1' and md.version('pywin32')=='312')
 ck(hashlib.sha256((R/'receipts.py').read_bytes()).hexdigest()=='74720b56530f5cc483801026634c9ca91488813a2c6a7b179f0152ec890a6efa')
 c=ssl.create_default_context();ck(c.verify_mode==ssl.CERT_REQUIRED and c.check_hostname)
 mock=MockProvider()
 t=synthetic_request('/api/v3/time',mock);ck(t['status']=='PASS_MOCK_RESPONSE' and mock.calls==0)
 _,safe=receipts.time_receipt(t['body'],t['transport']);ck(safe['status']=='PASS_DEMO_TIME_RESPONSE_SHAPE_ONLY')
 a=synthetic_request('/api/v3/account',mock);ck(a['status']=='PASS_MOCK_RESPONSE' and mock.calls==1)
 _,safe=receipts.account_receipt(a['body'],a['transport']);ck(safe['order_authorized_by_this_receipt'] is False)
 for bad in ('/api/v3/order','/api/v3/account?foo=bar','https://api.binance.com/api/v3/account','https://demo-api.binance.com.evil.invalid/api/v3/account'):
  old=mock.calls
  try:synthetic_request(bad,mock)
  except ValueError:ck(mock.calls==old)
  else:raise AssertionError('BAD_ROUTE')
 try:credential_contract(mock,'WRONG_ALIAS')
 except ValueError:ck(mock.calls==1)
 else:raise AssertionError('BAD_ALIAS')
 try:credential_contract(MockProvider(bad=True))
 except ValueError:ck(True)
 else:raise AssertionError('BAD_PROVIDER_RECEIPT')
 for status in (302,403,429,451):
  q=synthetic_request('/api/v3/account',mock,status);ck(q['status']=='HOLD_REMOTE_STATUS' and q['mock_requests']==1 and 'SENTINEL' not in str(q))
 out={'status':'PASS_NATIVE_WINDOWS_MOCK_PROVIDER_AND_TRANSPORT_ONLY','checks':N,'runtime':sys.version.split()[0],'requests':requests.__version__,'urllib3':urllib3.__version__,'pywin32':md.version('pywin32'),'sdk_installed':False,'wincred_callable_not_invoked':True,'mock_provider_calls':mock.calls,'exact_demo_routes_only':True,'redirects_false_mock_verified':True,'retry_total_zero':True,'trust_env_false':True,'tls_context_default_verified':True,'actual_tls_connection':False,'actual_credential_reads':0,'vault_entries_enumerated':0,'actual_signatures':0,'actual_network_requests':0,'account_calls':0,'credentials_output':0,'balance_values_output':0,'real_orders':0,'global_environment_changed':False}
 with (R/'native-smoke-technical.json').open('x',encoding='utf-8') as f:json.dump(out,f,sort_keys=True);f.write('\n')
 print(json.dumps(out,sort_keys=True))
if __name__=='__main__':
 try:main()
 except Exception:
  print(json.dumps({'status':'HOLD_NATIVE_MOCK_SMOKE','checks':N,'credential_reads':0,'network_requests':0,'credentials_output':0}));sys.exit(1)
