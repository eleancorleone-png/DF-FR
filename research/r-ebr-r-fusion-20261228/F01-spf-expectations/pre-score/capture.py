import pathlib,os,urllib.request,urllib.error,hashlib,json,zipfile,datetime
os.umask(0o077)
p=pathlib.Path('/home/northstarlab/df-fr-fusion-spf-20261228-private');p.mkdir(mode=0o700,exist_ok=False)
URLS={'spf.xlsx':'https://www.philadelphiafed.org/-/media/FRBP/Assets/Surveys-And-Data/survey-of-professional-forecasters/data-files/files/Mean_RECESS_Level.xlsx?hash=177B473A08F05FE5EF62292B36352526&sc_lang=en','release-dates.txt':'https://www.philadelphiafed.org/-/media/frbp/assets/surveys-and-data/survey-of-professional-forecasters/spf-release-dates.txt?hash=673DDAC864F629E70FEF0DCB88934863&la=en&sc_lang=en'}
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*a,**k):return None
op=urllib.request.build_opener(NoRedirect)
r={'scope':'Private noncommercial research; metadata only; no market return or forecast value scoring','attempts':[]}
for name,url in URLS.items():
 a={'file':name,'url':url,'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'attempt':1,'redirects_allowed':False};r['attempts'].append(a)
 try:
  with op.open(urllib.request.Request(url,headers={'User-Agent':'DF-FR private academic source research'}),timeout=35) as x:
   a['status']=x.status;a['content_type']=x.headers.get('Content-Type');b=x.read(8*1024*1024+1)
   if len(b)>8*1024*1024:raise ValueError('size bound')
   a['bytes']=len(b);a['sha256']=hashlib.sha256(b).hexdigest()
   (p/name).write_bytes(b)
   if name.endswith('.xlsx'):
    with zipfile.ZipFile(p/name) as z:a['zip_integrity']=z.testzip() is None;a['members']=len(z.namelist())
 except Exception as e:
  a['error']=str(e);a['error_type']=type(e).__name__
  if isinstance(e,urllib.error.HTTPError):a['status']=e.code
(p/'capture-receipt.json').write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps(r))
