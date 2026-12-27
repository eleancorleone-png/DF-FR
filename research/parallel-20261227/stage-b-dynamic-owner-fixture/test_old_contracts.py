"""Compare existing fixed archive contracts without opening prior DBs."""
import importlib.util,pathlib,sys,json
import sync_contract as c
old_mod,*raws=map(pathlib.Path,sys.argv[1:])
spec=importlib.util.spec_from_file_location('old_contract',old_mod);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
assert len(raws)==3
for p in raws:
 raw=p.read_bytes();a=m.from_projection(raw,'c'*64,1,1);b=c.from_projection(raw,'c'*64,1,1)
 assert a==b and m._check_envelope(a)==c._check_envelope(b)
print(json.dumps({'status':'PASS_FIXED_OLD_V01_V02_V03_ENVELOPES_UNCHANGED','versions':3,'no_receiver_db_opened':True,'no_producer_rerun':True},sort_keys=True))
