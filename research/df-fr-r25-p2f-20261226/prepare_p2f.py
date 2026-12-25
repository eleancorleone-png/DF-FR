import hashlib,json,pathlib,sys
from importlib.metadata import version
import fast
ROOT=pathlib.Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def need(x,m):
 if not x:raise ValueError(m)
orig=(ROOT/'native_extended.py').read_bytes();need(sha(orig)=='19f7c2b3057ead5b551f24750a3d089db73793dcd63e675f51db7a099dc1dc45','P2E_PIN')
need(orig.count(b'(120,1000,10000)')==2,'TWO_GUARDS')
candidate=orig.replace(b'(120,1000,10000)',b'(120,1000,10000,100000)')
(ROOT/'native_p2f.py').write_bytes(candidate)
praw=(ROOT/'panel.json').read_bytes();need(sha(praw)=='535e543cd5bde5f351dc3a123bc6b2637815e2fa411ac6023d65b30c4aadc556','P2E_PANEL')
p=json.loads(praw);c=p[0]['case'];prev=p[-1]
need(version('numpy')=='2.3.5','NUMPY')
r=fast.rows(40202,100000);s=fast.signals(c['ast'],r[:,6].reshape(1,-1),r[:,3].reshape(1,-1))[0].tolist();rr=r.tolist()
need(all(type(x)is int and x in (-1,0,1) for x in s),'SIGNALS')
ss=[None if x==-1 else bool(x) for x in s]
need([(-1 if x is None else int(x)) for x in ss]==s and ss[:5]==[None]*5,'SIGNAL_ROUNDTRIP')
need(rr[:10000]==prev['rows'] and ss[:10000]==prev['case']['signals'],'PREFIX')
cc={'seed':40202,'candidate':c['candidate'],'ast':c['ast'],'scene':'FR040-new-seed-40202','rows_sha':fast.digest(rr),'signal_sha':fast.digest(ss),'signals':ss}
cc['case_id']=fast.digest({k:cc[k] for k in ('seed','candidate','rows_sha','signal_sha')})
q={'n':100000,'case':cc,'rows':rr,'generator_bytes_sha256':sha(r.tobytes(order='C')),'expected_result_sha':None}
panel=[p[0],q]; b=json.dumps(panel,sort_keys=True,separators=(',',':')).encode();(ROOT/'panel_p2f.json').write_bytes(b)
print(json.dumps({'panel_sha256':sha(b),'candidate_sha256':sha(candidate),'p2e_panel_sha256':sha(praw),'prefix_10000_exact':True,'cases':[{'n':x['n'],'id':x['case']['case_id'],'rows_sha':x['case']['rows_sha'],'signal_sha':x['case']['signal_sha'],'expected_result_sha':x['expected_result_sha'],'generator_bytes_sha256':x.get('generator_bytes_sha256')} for x in panel]},sort_keys=True))
