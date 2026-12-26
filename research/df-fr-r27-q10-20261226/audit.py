"""Second exact byte/profile check plus destructive tests on disposable clones only."""
import pathlib,hashlib,json,sys,tempfile,os,shutil
from store import EXPECTED,canonical,restore,path_for
src=pathlib.Path(sys.argv[1]);r=json.loads(pathlib.Path(sys.argv[2]).read_text())
assert hashlib.sha256((src/"catalog.json").read_bytes()).hexdigest()==r["catalog_sha256"]
p=path_for(src,EXPECTED)
with p.open("rb") as f:assert hashlib.file_digest(f,"sha256").hexdigest()==EXPECTED["sha256"]
controls=[]
def reject(root,why):
    try:restore(root)
    except ValueError as e:assert str(e)==why;controls.append(why)
    else:raise AssertionError("EXPECTED_REJECTION")
with tempfile.TemporaryDirectory() as t:
    root=pathlib.Path(t)
    (root/"catalog.json").write_bytes(canonical(EXPECTED))
    reject(root,"OBJECT_MISSING")
    clone=path_for(root,EXPECTED);shutil.copyfile(p,clone)
    assert restore(root)["sha256"]==EXPECTED["sha256"]
    with clone.open("r+b") as f:b=f.read(1);f.seek(0);f.write(bytes([b[0]^1]))
    reject(root,"OBJECT_HASH")
    clone.write_bytes(b"short")
    reject(root,"OBJECT_SIZE")
    shutil.copyfile(p,clone)
    bad={**EXPECTED,"kind":"SETTLED_FUNDING"}
    (root/"catalog.json").write_bytes(canonical(bad))
    reject(root,"MANIFEST_MISMATCH")
    (root/"catalog.json").write_bytes(canonical(EXPECTED))
    os.chmod(root,0o755)
    reject(root,"PRIVATE_WORKSPACE")
    os.chmod(root,0o700)
assert restore(src)["rows"]==3600
print(json.dumps({"status":"PASS_SCOPED_LOCAL_CATALOG_NEGATIVE_CONTROLS","independent_stdlib_hash_match":True,"controls":controls,"original_unchanged":True,"raw_exported":False},sort_keys=True))
