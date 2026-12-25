"""Package an exact synthetic DF-FR dashboard candidate; no serving or publication."""
import base64,gzip,hashlib,json,pathlib,shutil,subprocess,sys,tempfile,zipfile
from html.parser import HTMLParser
def sha(x):return hashlib.sha256(x).hexdigest()
def need(x,m):
 if not x:raise ValueError(m)
def check(b,h,m):
 need(sha(b)==h,m);return b
PIN={
'html':'3f96bebeeaa20e144417cc8f2a234f4a6f9b9e887a54a333251bc4e07e1235bf',
'projection':'6c27c3c5f66be91537dbc38e914c7324e0ae13b3af9937de179a60af264dd876',
'patched':'40e0f25a9c84be6044d1c777a5f09394ab9c7acc13b46628385723ae7d38f4a0',
'patch':'e7e10c41121c283f6dfa2c45f6e5f325c16c04863fc789f353dd693a91e73e47',
'outer':'0fd61668ec1b4e6e8e81fd9916438d116f12b941678f680a51663f94b8210b53',
'inner':'ce218721a2c44fb15982563281d7feaa3ae8ec5fa47ca8c4671453eb6edf7c5f',
'style.css':'8430ef8e7fd227992bdb68cf50f8bf7d9dc86bf58b40dfdd847ce0cbf91b5dbd',
'app.js':'848e70eec665653a666d3c409dbee86aae2314f9e860d1ab67635cb4aad7e5f5'}
class Dependencies(HTMLParser):
 def __init__(self):super().__init__();self.refs=[]
 def handle_starttag(self,t,attrs):
  d=dict(attrs)
  if t=='link' and d.get('rel')=='stylesheet':self.refs.append(d.get('href'))
  if t=='script' and 'src' in d:self.refs.append(d['src'])
def body(repo):
 p=repo/'research/financial-lab';f=p/'DF-FR-051'
 html=check(gzip.decompress(base64.b64decode((f/'index.html.gz.b64.1').read_bytes().strip()+(f/'index.html.gz.b64.2').read_bytes().strip(),validate=True)),PIN['html'],'HTML_PIN')
 projection=check(gzip.decompress(base64.b64decode((f/'projection.gz.b64').read_bytes().strip(),validate=True)),PIN['projection'],'PROJECTION_PIN')
 patch=check((repo/'research/df-fr-r25-u1-20261226/label_patch.py').read_bytes(),PIN['patch'],'PATCH_PIN')
 outer=check((p/'DF-FR-037-evidence-1.part').read_bytes()+(p/'DF-FR-037-evidence-2.part').read_bytes(),PIN['outer'],'ARCHIVE_PIN')
 inner=check(gzip.decompress(base64.b64decode(json.loads(outer)['data'],validate=True)),PIN['inner'],'INNER_PIN')
 files=json.loads(inner)['files']
 css=check(base64.b64decode(files['v5/dist/style.css'],validate=True),PIN['style.css'],'CSS_PIN')
 js=check(base64.b64decode(files['v5/dist/app.js'],validate=True),PIN['app.js'],'JS_PIN')
 with tempfile.TemporaryDirectory(prefix='df-fr-u3-input-') as t:
  w=pathlib.Path(t);(w/'index.html').write_bytes(html);(w/'projection.json').write_bytes(projection);(w/'label_patch.py').write_bytes(patch)
  subprocess.run([sys.executable,'-I','-B',str(w/'label_patch.py')],check=True,capture_output=True,timeout=20)
  candidate=check((w/'index-label-candidate.html').read_bytes(),PIN['patched'],'CANDIDATE_PIN')
  need((w/'index.html').read_bytes()==html and (w/'projection.json').read_bytes()==projection,'INPUT_CHANGE')
 return {'index.html':candidate,'style.css':css,'app.js':js}
def build(repo,dest):
 need(not dest.exists(),'DEST_EXISTS')
 m=body(repo);d=Dependencies();d.feed(m['index.html'].decode())
 need(d.refs==['style.css','app.js'] and set(d.refs)<=set(m),'DEPENDENCIES')
 manifest={'scope':'synthetic_static_local_candidate_only','source':'FR051/U1 plus FR037 original assets','assets':{n:{'sha256':sha(b),'bytes':len(b)} for n,b in sorted(m.items())},'references':d.refs,'deployment':'NOT_DONE','browser':'U2_DESKTOP_SCOPED_ONLY_TRUE_390_HOLD'}
 m['manifest.json']=(json.dumps(manifest,sort_keys=True,separators=(',',':'))+'\n').encode()
 with zipfile.ZipFile(dest,'x',compression=zipfile.ZIP_STORED) as z:
  for n,b in sorted(m.items()):
   i=zipfile.ZipInfo(n,date_time=(2026,12,26,0,0,0));i.create_system=3;i.external_attr=0o100644<<16;z.writestr(i,b)
 with zipfile.ZipFile(dest) as z:
  need(z.namelist()==sorted(m) and z.testzip() is None and all(z.read(n)==b for n,b in m.items()),'ZIP_READBACK')
 return {'zip_sha256':sha(dest.read_bytes()),'files':sorted(m),'manifest':manifest}
if __name__=='__main__':
 print(json.dumps(build(pathlib.Path(sys.argv[1]),pathlib.Path(sys.argv[2])),sort_keys=True))
