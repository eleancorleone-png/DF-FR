from pathlib import Path
import importlib.util,sys,tempfile,subprocess,shutil,json,hashlib,zipfile
root=Path(__file__).resolve().parent; repo=Path(sys.argv[1]);work=Path(tempfile.mkdtemp(prefix='u3-check-'))
sp=importlib.util.spec_from_file_location('candidate',root/'build_static.py');m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
checks={}
def eq(n,a,b):
 checks[n]=a==b
 if a!=b:raise AssertionError((n,a,b))
def run(r,p):return subprocess.run([sys.executable,'-I','-B',str(root/'build_static.py'),str(r),str(p)],capture_output=True,text=True)
a,b=work/'first.zip',work/'second.zip'
a1=run(repo,a);b1=run(repo,b);eq('fresh_process_exits',[a1.returncode,b1.returncode],[0,0]);eq('deterministic_outputs',a.read_bytes(),b.read_bytes())
with zipfile.ZipFile(a) as z:
 names=z.namelist();eq('exact_files',names,['app.js','index.html','manifest.json','style.css'])
 manifest=json.loads(z.read('manifest.json'));eq('dependency_references',manifest['references'],['style.css','app.js'])
 for name,pin in [('index.html','patched'),('app.js','app.js'),('style.css','style.css')]:
  h=hashlib.sha256(z.read(name)).hexdigest();eq(name+'_pin',h,m.PIN[pin]);eq(name+'_manifest',h,manifest['assets'][name]['sha256'])
 eq('no_hosting',any('.openai' in n or 'hosting' in n for n in names),False)
old=hashlib.sha256(a.read_bytes()).hexdigest();rr=run(repo,a);eq('overwrite_reject',rr.returncode!=0 and 'DEST_EXISTS' in rr.stderr,True);eq('original_zip_unchanged',hashlib.sha256(a.read_bytes()).hexdigest(),old)
# substitute only two public synthetic input files in an independent copy
bad=work/'bad';paths=['research/financial-lab/DF-FR-051/index.html.gz.b64.1','research/financial-lab/DF-FR-051/index.html.gz.b64.2','research/financial-lab/DF-FR-051/projection.gz.b64','research/df-fr-r25-u1-20261226/label_patch.py','research/financial-lab/DF-FR-037-evidence-1.part','research/financial-lab/DF-FR-037-evidence-2.part']
for p in paths:
 d=bad/p;d.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(repo/p,d)
q=bad/paths[-1];raw=q.read_bytes();q.write_bytes(raw+b' ');target=work/'tampered.zip';rr=run(bad,target);eq('altered_source_refused',rr.returncode!=0 and 'ARCHIVE_PIN' in rr.stderr and not target.exists(),True)
q.write_bytes(raw);q.unlink();target=work/'missing.zip';rr=run(bad,target);eq('missing_source_refused',rr.returncode!=0 and not target.exists(),True)
print(json.dumps({'status':'PASS_SCOPED_REPRODUCIBLE_STATIC_PACKAGE','checks':checks,'zip_sha256':old,'zip_bytes':a.stat().st_size,'files':names,'actual_browser':'U2 desktop scoped; true 390px HOLD','deployment':'NOT_DONE'},sort_keys=True))
