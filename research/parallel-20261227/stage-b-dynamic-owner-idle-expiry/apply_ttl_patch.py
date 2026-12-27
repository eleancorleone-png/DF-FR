"""Apply only fixed v7 local fixture timer edit to caller-provided isolated candidate.
No network, data, authentication or private Site source in this file.
"""
import hashlib, json, pathlib, sys
if len(sys.argv)!=3: raise SystemExit("Usage: apply_ttl_patch.py INPUT OUTPUT")
source, target=map(pathlib.Path,sys.argv[1:])
sha=lambda b:hashlib.sha256(b).hexdigest()
raw=source.read_bytes()
assert sha(raw)=="fa09b7887f387cdd18864369e8bbd4bc43428c32a2e089719306fde26615f857"
s=raw.decode("utf-8")
SWAPS=json.loads("[[\"let generation=0;\\nfunction clear(msg){list.textContent\",\"let generation=0,localExpiry=null,localTimer=null;\\nconst monotonicNow=()=>typeof performance==='undefined'?Date.now():performance.now();\\nfunction cancelLocalExpiry(){if(localTimer!==null){clearTimeout(localTimer);localTimer=null}localExpiry=null}\\nfunction clear(msg){cancelLocalExpiry();list.textContent\"],[\"function article(label\",\"function checkLocalExpiry(){\\n const x=localExpiry;if(!x)return false;\\n if(localTimer!==null){clearTimeout(localTimer);localTimer=null}\\n const wall=Date.now()-x.startedWall,mono=monotonicNow()-x.startedMono,remaining=x.remaining-Math.max(wall,mono);\\n if(x.own!==generation||select.value!=='local_fixture'||!Number.isFinite(remaining)||wall<0||mono<0||remaining<=0){clear('HOLD / B 本地观察已过期或时钟未知');return false}\\n localTimer=setTimeout(()=>{if(localExpiry===x)checkLocalExpiry()},remaining);return true\\n}\\nfunction armLocalExpiry(q,own,startedWall,startedMono){\\n localExpiry={own,startedWall,startedMono,remaining:60000-Math.max(q.displayed_ms-q.source_read_ms,q.displayed_ms-q.received_ms)};\\n return checkLocalExpiry()\\n}\\nfunction article(label\"],[\"async function refresh(){const own=++generation,id=select.value;clear('读取中');\",\"async function refresh(){const own=++generation,id=select.value,startedWall=Date.now(),startedMono=monotonicNow();clear('读取中');\"],[\"q.displayed_ms-q.received_ms>60000)throw Error('source')}else if\",\"q.displayed_ms-q.received_ms>60000)throw Error('source');if(!armLocalExpiry(q,own,startedWall,startedMono))return}else if\"],[\"select.onchange=refresh;document.getElementById('b-readview-refresh').onclick=refresh;refresh()})();`;\",\"select.onchange=refresh;document.getElementById('b-readview-refresh').onclick=refresh;\\nif(typeof document.addEventListener==='function')document.addEventListener('visibilitychange',checkLocalExpiry);\\nif(typeof window!=='undefined'&&typeof window.addEventListener==='function'){\\n window.addEventListener('pageshow',checkLocalExpiry);window.addEventListener('focus',checkLocalExpiry);\\n window.addEventListener('offline',()=>{if(select.value==='local_fixture'){++generation;clear('HOLD / B 后台断连')}});\\n}\\nrefresh()})();`;\"]]")
for before,after in SWAPS:
    assert s.count(before)==1
    s=s.replace(before,after)
result=s.encode("utf-8")
assert sha(result)=="3442d15ec43a91ab8811b105ff960fe5035fb222488ce6df21373fc127548172"
with target.open("xb") as f: f.write(result)
print(sha(result))
