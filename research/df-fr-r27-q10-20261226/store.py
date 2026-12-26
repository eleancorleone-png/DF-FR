"""Local private workspace catalog pilot, content-addressed raw object."""
import pathlib,os,json,hashlib,sys,stat,re
import pyarrow.fs as fs
from pyarrow import parquet as pq
EXPECTED={"source":"CryptoHFTData","object":"binance_futures/2026-12-04/23/BTCUSDT_mark_price.parquet","bytes":115601,"sha256":"06596ac8e40f6c3e6f46e5ad572a8fa2e1c33cd9203b5d5fa0266c4c86265b0e","license_status":"PROVISIONAL_PRIVATE_SAMPLE","kind":"OBSERVED_PROJECTED_RATE_ONLY"}
def need(x,why):
    if not x:raise ValueError(why)
def canonical(x):return (json.dumps(x,sort_keys=True,separators=(",",":"))+"\n").encode()
def hash_file(path):
    # Arrow read interface shared with future S3/GCS reader, local backend only.
    h=hashlib.sha256()
    with fs.LocalFileSystem().open_input_stream(str(path)) as f:
        while b:=f.read(65536):h.update(b)
    return h.hexdigest()
def validate_manifest(m):
    need(type(m)is dict and m==EXPECTED,"MANIFEST_MISMATCH")
def validate_file(p,m):
    need(p.is_file() and not p.is_symlink(),"OBJECT_MISSING")
    need(p.stat().st_size==m["bytes"],"OBJECT_SIZE")
    need(hash_file(p)==m["sha256"],"OBJECT_HASH")
def private(root):
    need(root.is_dir() and not root.is_symlink() and stat.S_IMODE(root.stat().st_mode)==0o700,"PRIVATE_WORKSPACE")
def path_for(root,m):return root/(m["sha256"]+".parquet")
def ingest(root):
    private(root);validate_manifest(EXPECTED)
    raw=root/"private-sample.bin";validate_file(raw,EXPECTED)
    dest=path_for(root,EXPECTED);manifest=root/"catalog.json"
    if dest.exists():validate_file(dest,EXPECTED);status="REUSED_EXACT_LOCAL_OBJECT"
    else:os.link(raw,dest);validate_file(dest,EXPECTED);status="CREATED_CONTENT_ADDRESS"
    if manifest.exists():validate_manifest(json.loads(manifest.read_text()))
    else:
        with manifest.open("xb") as f:f.write(canonical(EXPECTED));f.flush();os.fsync(f.fileno())
    need(stat.S_IMODE(dest.stat().st_mode)==0o600,"RAW_FILE_MODE")
    return {"status":status,"bytes":dest.stat().st_size,"sha256":EXPECTED["sha256"],"catalog_sha256":hashlib.sha256(manifest.read_bytes()).hexdigest(),"same_inode":raw.stat().st_ino==dest.stat().st_ino,"raw_exported":False}
def restore(root):
    private(root);manifest=root/"catalog.json"
    need(manifest.is_file() and not manifest.is_symlink(),"MANIFEST_MISSING")
    m=json.loads(manifest.read_text());validate_manifest(m)
    p=path_for(root,m);validate_file(p,m)
    with fs.LocalFileSystem().open_input_file(str(p)) as source:
        f=pq.ParquetFile(source)
        rows=f.metadata.num_rows
        need(0<rows<=100000,"ROW_CAP")
        # A separate caller may read permitted data locally from this source.
    return {"status":"PASS_SCOPED_LOCAL_REOPEN","bytes":m["bytes"],"sha256":m["sha256"],"catalog_sha256":hashlib.sha256(manifest.read_bytes()).hexdigest(),"rows":rows,"backend":"Arrow LocalFileSystem","raw_exported":False}
if __name__=="__main__":
    root=pathlib.Path(sys.argv[2]).resolve()
    print(json.dumps({"ingest":ingest,"restore":restore}[sys.argv[1]](root),sort_keys=True))
