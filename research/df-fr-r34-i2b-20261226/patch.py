import pathlib,hashlib,json
p=pathlib.Path(__file__).parent
def sha(b):return hashlib.sha256(b).hexdigest()
raw=(p/"i2a_native.py").read_bytes();assert sha(raw)=="d5804f25546c0bef8d2eac5a9a0948d5af9251ad02a0fc10f16c5ebd1a0f8d48"
s=raw.decode()
a="""  for key in [('ASK',100*c+5),('BID',100*c-5)]:
   if key in last_depth and last_depth[key]!=size:consumed.pop(key,None)
   last_depth[key]=size
"""
b="""    key=('ASK' if s else 'BID',px);prior=consumed.get(key,0);available=size-prior;"""
c="""    key=('ASK' if s else 'BID',px)
    # R28-E03-C scoped actual observation: matching-attempt-conditioned size reset.
    if key in last_depth and last_depth[key]!=size:consumed.pop(key,None)
    last_depth[key]=size
    prior=consumed.get(key,0);available=size-prior;"""
assert s.count(a)==s.count(b)==1
new=s.replace(a,"").replace(b,c)
# Exact preservation of all code except the oracle function.
start="def expected(";end="def verify("
assert s[:s.index(start)]==new[:new.index(start)] and s[s.index(end):]==new[new.index(end):]
compile(new,"native_i2.py","exec");(p/"native_i2.py").write_text(new)
old=json.loads((p/"i2a_freeze.json").read_bytes());assert sha((p/"i2a_freeze.json").read_bytes())=="3889d12dac561b429d1f25d7bba8cb8633d55dc0895b2d7e6e4e3d35a278044c"
f=dict(old,native_sha=sha(new.encode()),i2a_freeze_sha="3889d12dac561b429d1f25d7bba8cb8633d55dc0895b2d7e6e4e3d35a278044c",root_cause_evidence="9d9c240fc145ebd6ad96aad0f8764f391a62b9b3",oracle_change="ONLY_MATCH_ATTEMPT_LAST_DISPLAYED_SIZE",same_native_strategy=True)
b=json.dumps(f,sort_keys=True,separators=(",",":"),allow_nan=False).encode();(p/"freeze.json").write_bytes(b)
r=(p/"i2a_run.py").read_text()
assert r.count("3889d12dac561b429d1f25d7bba8cb8633d55dc0895b2d7e6e4e3d35a278044c")==1
(p/"run.py").write_text(r.replace("3889d12dac561b429d1f25d7bba8cb8633d55dc0895b2d7e6e4e3d35a278044c",sha(b)))
print(json.dumps({"new_native_oracle_sha":sha(new.encode()),"freeze_sha":sha(b),"native_outside_oracle_unchanged":True}))
