import os,pathlib,urllib.request,urllib.error,hashlib,json,zipfile,datetime
os.umask(0o077);p=pathlib.Path('/home/northstarlab/df-fr-fusion-f05-long-reversal-20261228-private');p.mkdir(mode=0o700,exist_ok=False)
url='https://mba.tuck.dartmouth.edu/pages/Faculty/ken.french/ftp_202412/6_Portfolios_ME_Prior_60_13_CSV.zip'
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*a,**k):return None
r={'source':url,'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'attempts':1,'redirects_allowed':False,'scope':'academic summary use, raw private; no economic score'}
try:
 with urllib.request.build_opener(NoRedirect).open(urllib.request.Request(url,headers={'User-Agent':'DF-FR private academic source research'}),timeout=40) as x:
  r['status']=x.status;r['content_type']=x.headers.get('Content-Type');b=x.read(12*1024*1024+1)
  if len(b)>12*1024*1024:raise ValueError('source cap')
  r['bytes']=len(b);r['sha256']=hashlib.sha256(b).hexdigest();(p/'source.zip').write_bytes(b)
  with zipfile.ZipFile(p/'source.zip') as z:
   r['members']=[{'name':i.filename,'bytes':i.file_size} for i in z.infolist()];r['integrity']=z.testzip() is None
except Exception as e:
 r['error_type']=type(e).__name__;r['error']=str(e)
 if isinstance(e,urllib.error.HTTPError):r['status']=e.code
(p/'capture-receipt.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
