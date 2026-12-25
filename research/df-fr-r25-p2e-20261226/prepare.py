import hashlib,json,sys,pathlib
from importlib.metadata import version
ROOT=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT))
def sha(x):return hashlib.sha256(x).hexdigest()
def need(x,m):
 if not x:raise ValueError(m)
def load(p,h):
 b=(ROOT/p).read_bytes();need(sha(b)==h,p);return b
load('fast.py','9fc4fa6323b68107b3f6843309183bfb8e4657f1395808e8bd2da8923e08b9d3')
source=load('native.py','c338bef0edba1f0881dca99188b373892e0bbf011765d19ba08a005ade88da61').decode()
# Exact two guards only. Original remains untouched.
for old,new in [('len(rows)==len(oracle)==len(seq)==len(source_rows)==120','len(rows)==len(oracle)==len(seq)==len(source_rows) and len(rows) in (120,1000,10000)'),('len(CS)==len(seq)==120','len(CS)==len(seq) and len(CS) in (120,1000,10000)')]:
 need(source.count(old)==1,'PATCH_UNIQUE');source=source.replace(old,new)
(ROOT/'native_extended.py').write_text(source)
import fast
need(version('numpy')=='2.3.5','NUMPY')
m=json.loads(load('manifest.json','75248976aa2033313fb90c036683a36835464eb6c70f74b1e39e88fbdbb56501'))
h=json.loads(load('historical.json','e802c9048e6bf0278ab81420dbbb9226ce04f6edce4a25b17af0df0567c7f33a'))
k='ab1f8700ee2668e5cef4f3e6ba91bb763cf2b735eeb6dd36bd5d39e2a9b242c2'
c=next(x for x in m['cases'] if x['case_id']==k);rows=m['scenes'][c['scene']]['rows']
need(fast.digest(rows)==c['rows_sha'] and fast.digest(c['signals'])==c['signal_sha'],'REFERENCE')
ref=[x['result'] for a in ('parallel_pair','serial_pair','remaining') for x in h[a]['cases'] if x['case_id']==k]
need(ref and all(r==ref[0] for r in ref),'HISTORICAL')
panel=[{'n':120,'case':c,'rows':rows,'expected_result_sha':fast.digest(ref[0])}]
prior=None
for size in (1000,10000):
 r=fast.rows(40202,size);s=fast.signals(c['ast'],r[:,6].reshape(1,-1),r[:,3].reshape(1,-1))[0].tolist();rr=r.tolist();ss=[None if x==-1 else bool(x) for x in s]
 need(all(type(x)is int and x in (-1,0,1) for x in s) and [(-1 if x is None else int(x)) for x in ss]==s and ss[:5]==[None]*5,'SIGNALS')
 if prior is not None:need(rr[:1000]==prior[0] and ss[:1000]==prior[1],'PREFIX')
 prior=(rr,ss)
 cc={'seed':40202,'candidate':c['candidate'],'ast':c['ast'],'scene':'FR040-new-seed-40202','rows_sha':fast.digest(rr),'signal_sha':fast.digest(ss),'signals':ss}
 cc['case_id']=fast.digest({k:cc[k] for k in ('seed','candidate','rows_sha','signal_sha')})
 panel.append({'n':size,'case':cc,'rows':rr,'generator_bytes_sha256':sha(r.tobytes(order='C')),'expected_result_sha':None})
(ROOT/'panel.json').write_text(json.dumps(panel,sort_keys=True,separators=(',',':')))
print(json.dumps({'panel_sha256':sha((ROOT/'panel.json').read_bytes()),'extended_sha256':sha((ROOT/'native_extended.py').read_bytes()),'cases':[{'n':q['n'],'id':q['case']['case_id'],'rows_sha':q['case']['rows_sha'],'signal_sha':q['case']['signal_sha'],'generator_bytes_sha256':q.get('generator_bytes_sha256'),'expected_result_sha':q['expected_result_sha']} for q in panel]},sort_keys=True))
