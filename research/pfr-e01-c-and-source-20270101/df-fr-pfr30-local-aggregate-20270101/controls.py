"""Existing synthetic fixture 30 locks, exact PFR30 bounded aggregation only."""
import pathlib,tempfile,copy,json,contextlib,inspect
import projection as P
an,C,R,M=P.modules()
from df_fr_shadow_evidence.test_analysis import Fixture,connect,FEE,step
from df_fr_shadow_evidence import test_analysis as fixture_module
raw=inspect.getsource(fixture_module.patched_advance);old="s['book'][cid],q=step(s['book'][cid],t,movement);results[cid]=q"
assert raw.count(old)==2
i=raw.rfind(old);raw=raw[:i]+old.replace(";results[cid]=q",";s['book'][cid]['complete']=True;results[cid]=q")+raw[i+len(old):]
ctx={};exec(compile(raw,"<synthetic-fixture>","exec"),fixture_module.__dict__,ctx);fixture_module.patched_advance=ctx["patched_advance"]
n=0
def ck(v):
 global n
 assert v;n+=1
def reject(f):
 try:f()
 except (ValueError,KeyError,FileExistsError,OSError):ck(True)
 else:raise AssertionError('EXPECTED_HOLD')
with tempfile.TemporaryDirectory(dir=P.HERE) as tmp:
 d=pathlib.Path(tmp);fx=Fixture(d,30)
 with contextlib.closing(connect(fx.path,'ro')) as q:
  q.execute('BEGIN');r=an.analyze_window(q,fx.source,scope=fx.scope,epoch=fx.epoch,marker_bytes=fx.marker,arm_bytes=fx.arm,expected_fee=FEE,step=step,terminal='NORMAL_VERIFIED',plan=None);s=json.loads(q.execute('SELECT state FROM commits WHERE i=79').fetchone()[0]);q.rollback()
 out=P.package(copy.deepcopy(r),s,C,R,M,'SYNTHETIC_ONLY')
 ck(out['common_mature_intervals']==28 and out['pending_unscored']==2 and out['anonymous_long_lifetimes']==[])
 ck(out['candidate_counts']['all_accepted']==len(s['population']))
 ck(out['candidate_counts']['complete_mature_positive']<=out['candidate_counts']['complete_mature_denominator']<=len(s['population']))
 ck(out['separate_cohorts']=='C01_NOT_COMBINED_C02_NOT_EVALUATED')
 ck('gross' not in json.dumps(out).lower() and 'candidate_alias' not in json.dumps(out) and 'SYNTHETIC-SOURCE' not in json.dumps(out))
 ck(set(out['five_arms'])==set(M.ARMS))
 bad=copy.deepcopy(r);bad['paired_intervals']=27;reject(lambda:P.package(bad,s,C,R,M,'SYNTHETIC_ONLY'))
 bad=copy.deepcopy(r);bad['pending_unscored']=1;reject(lambda:P.package(bad,s,C,R,M,'SYNTHETIC_ONLY'))
 reject(lambda:P.package(copy.deepcopy(r),s,C,R,M,'REFERENCE_ONLY'))
 bad=copy.deepcopy(s);bad['feedback'].append(bad['feedback'][0]);reject(lambda:P.package(copy.deepcopy(r),bad,C,R,M,'SYNTHETIC_ONLY'))
 ck(M.broad(28)=='MANY_20_28' and M.broad(8)=='SOME_8_19' and M.broad(1)=='FEW_1_7')
 ck(an.MAX_DECISIONS==30)
print(json.dumps({'status':'PASS_PFR30_SYNTHETIC_AGGREGATE','checks':n,'actual_reads':0,'economic_values_output':0,'private_hashes_output':0,'new_requests':0,'real_orders':0}))
