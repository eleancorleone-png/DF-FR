import pathlib,os,runpy,subprocess,sys,json,sqlite3,hashlib,zipfile
P=pathlib.Path('/mnt/d/Backup/Documents/ChatGPT/DF-FR-NodeProbe/2026-12-31')
D=pathlib.Path('/home/northstarlab/df-fr-c-attribution-r1-independent-20261231-private')
base=D/'scratch';old=D/'old/candidate';new=D/'new/candidate'
fixture=P/'df-fr-stage-c-attribution-cold/outputs/df-fr-pool-attribution-cold-test.py'
cold=runpy.run_path(str(fixture));g=cold['Case'].guest.__globals__;g['GUARD']=g['GUARD'].replace('runtime = pathlib.Path(sys.executable).resolve().parent','runtime = pathlib.Path("/usr")')
guard=g['GUARD'].split("if mode == 'probe-socket':",1)[0]
C=cold['Case'];out={}
def fault(entry,args,body):
 script=guard+'\nsys.argv = sys.argv[4:]\n'+body
 p=subprocess.run([sys.executable,'-I','-B','-c',script,str(entry.parent if entry.is_file() else entry),str(base),'fault',str(entry),*map(str,args)],cwd=base,capture_output=True)
 assert p.returncode==74,(p.returncode,p.stderr)
zip_hook="from zipfile import ZipFile\noriginal=ZipFile.writestr\ndef stop(self,*a,**kw):\n original(self,*a,**kw);self.fp.flush();os._exit(74)\nZipFile.writestr=stop\nrunpy.run_path(sys.argv[0],run_name='__main__')"
schema_hook="sys.path.insert(0,sys.argv[0])\nimport lifecycle\noriginal=lifecycle.L._init_storage\ndef stop(*a):\n original(*a);os._exit(74)\nlifecycle.L._init_storage=stop\nlifecycle.main()"
for entry,label in ((old,'old'),(new,'new')):
 z=base/(label+'-cut.zip');fault(entry/'build_portable.py',[z],zip_hook)
 assert z.exists()==(label=='old')
 if label=='old': assert not zipfile.is_zipfile(z)
 else:
  p=subprocess.run([sys.executable,'-I','-B',str(entry/'build_portable.py'),str(z)],capture_output=True);assert p.returncode==0 and zipfile.is_zipfile(z)
 c=C(base,entry,'initcut'+label);fault(entry,[c.root,'init'],schema_hook)
 assert (c.root/'mock.sqlite').exists()==(label=='old')
 if label=='old':
  c.call('recover',rc=2);c.call('init',rc=2)
 else:
  rr=c.call('init');assert rr['ledger_events']==2 and c.call('recover')==rr
 out[label]={'partial_zip':label=='old','partial_db':label=='old'}
for post in (False,True):
 c=C(base,new,'linkcut'+str(post));hook="original=os.link\ndef stop(*a,**kw):\n"+(" original(*a,**kw)\n" if post else "")+" os._exit(74)\nos.link=stop\nrunpy.run_path(sys.argv[0],run_name='__main__')"
 fault(new,[c.root,'init'],hook);assert (c.root/'mock.sqlite').exists()==post
 if post: assert c.call('recover')['ledger_events']==2;c.unchanged('init')
 else: assert c.call('init')['ledger_events']==2
 out['linkcut'+str(post)]={'published':post}
c=C(base,new,'orphanreceipt');c.open(cold['config']());a1,_,b2=cold['OWNERS'];i=c.admit(cold['targets'](1,1,1,1),2,[(a1,1),(b2,1)]);q=c.prepare(i,1000,0);c.call('pause')
for prefix in ('provider-','cancel-provider-'):
 f=c.root/(prefix+q['intent_id']+'.json');f.write_bytes(b'{}\n');c.unchanged('abandon_unsent',q);assert f.read_bytes()==b'{}\n';f.rename(base/(prefix+'orphan-preserved.json'))
assert c.call('recover')['reserved_cash']==52
out['orphan']={'denied':2,'reserved':52}
(D/'supplement.json').write_text(json.dumps(out,indent=2));print(json.dumps(out))
