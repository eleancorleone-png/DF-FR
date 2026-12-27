"""Fixed wheel acquisition only from official hash-pinned public PyPI hosts."""
import hashlib,json,urllib.request
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse
ROOT=Path(__file__).resolve().parent
rows=json.loads((ROOT/'official-wheel-lock.json').read_text())
assert len(rows)==9 and sum(r['size'] for r in rows)==207006779
p=ROOT/'wheelhouse';p.mkdir(exist_ok=False)
def get(r):
    assert urlparse(r['url']).scheme=='https' and urlparse(r['url']).hostname=='files.pythonhosted.org'
    assert r['filename']==Path(r['filename']).name and r['filename'].endswith('.whl')
    dst=p/r['filename']; h=hashlib.sha256();n=0
    with urllib.request.urlopen(r['url'],timeout=60) as f,dst.open('xb') as out:
        assert urlparse(f.geturl()).hostname=='files.pythonhosted.org'
        while chunk:=f.read(1024*1024):
            n+=len(chunk);assert n<=r['size'];h.update(chunk);out.write(chunk)
    assert n==r['size'] and h.hexdigest()==r['sha256']
    return {'filename':r['filename'],'size':n,'sha256':h.hexdigest()}
with ThreadPoolExecutor(max_workers=3) as x:results=list(x.map(get,rows))
print(json.dumps(results,sort_keys=True,indent=2))
