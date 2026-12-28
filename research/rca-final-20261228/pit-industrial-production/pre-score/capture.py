import os,urllib.request,urllib.error,hashlib,json,datetime,zipfile,pathlib
os.umask(0o077)
p=pathlib.Path('/home/northstarlab/df-fr-pit-ipt-20261228-private'); p.mkdir(mode=0o700,exist_ok=False)
url='https://www.philadelphiafed.org/-/media/FRBP/Assets/Surveys-And-Data/real-time-data/data-files/xlsx/iptMvMd.xlsx?hash=71A0CD9AD2C8828F0B041196CBFB7E5E&sc_lang=en'
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*a,**k): return None
opener=urllib.request.build_opener(NoRedirect)
r={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'url':url,'attempts':1,'redirects_allowed':False,'scope':'noncommercial private research source only; no return/economic scoring'}
try:
 with opener.open(urllib.request.Request(url,headers={'User-Agent':'DF-FR private academic research source check'}),timeout=35) as x:
  r['status']=x.status; r['content_type']=x.headers.get('Content-Type'); b=x.read(32*1024*1024+1)
  if len(b)>32*1024*1024: raise ValueError('source exceeds cap')
  r['bytes']=len(b);r['sha256']=hashlib.sha256(b).hexdigest()
  (p/'source.xlsx').write_bytes(b)
  with zipfile.ZipFile(p/'source.xlsx') as z:
   r['members']=len(z.namelist());r['xlsx_workbook_present']='xl/workbook.xml' in z.namelist();r['integrity']=z.testzip() is None
except Exception as e:
 r['error_type']=type(e).__name__;r['error']=str(e)
 if isinstance(e,urllib.error.HTTPError):r['status']=e.code
(p/'source-receipt.json').write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps(r))
