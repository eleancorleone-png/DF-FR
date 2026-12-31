import experiment as E, numpy as np, math, json
n=0
def ck(v):
 global n
 assert v;n+=1
def eq(a,b):return math.isclose(a,b,rel_tol=1e-12,abs_tol=1e-12)
# Kish weights and collapsed within-origin common-shock cluster.
a,b=E.support([1]*3,[0,0,0]);ck(eq(a,3) and eq(b,1))
a,b=E.support([1]*3,[0,5,10]);ck(eq(a,3) and eq(b,3))
a,b=E.support([1,2,3],[0,1,6]);ck(eq(a,36/14) and eq(b,2))
a,b=E.support([1,2,3]*3,[0,1,6]*3);ck(eq(b,2) and a>2)
ck(E.weighted([],[],[]) is None)
ck(E.native_hard([1,2]) is None)
ck(E.native_hard([1,2,3])==(2.,1/math.sqrt(3),3.,3.))
ck(E.shrink((.1,.01,3,3),(-.1,.01,3,3)) is None)
ck(E.shrink((.1,.01,100,2),(.1,.01,30,8)) is None)
p=E.shrink((.1,.01,5,3),(.2,.02,30,8));ck(eq(p[0],.125) and p[1]>=.02 and p[3]==3)
# Time/recipe/late birth checks, future suffix cannot affect earlier inputs.
x=np.linspace(-1,1,20);y=np.zeros((20,4));recipe=np.arange(20)//5
o,h,c,w,wp,l=E.histories(10,x,y,recipe,6)
ck(max(o)==7 and np.all(o[wp>0]<6) and np.all(o[w>0]>=6))
ck(np.sum(h)==0 and np.sum(c)>0)
y[8:]=999;x[11:]=-999
o2,h2,c2,w2,wp2,l2=E.histories(10,x,y,recipe,6)
ck(all(np.array_equal(u,v) for u,v in zip((o,h,c,w,wp,l),(o2,h2,c2,w2,wp2,l2))))
# Same initial random paths for 30/191; report they overlap, not independent.
for name in E.P['worlds']:
 z=E.evaluate(7001,name,30);r=z[1]
 ck(r['cash']['net']==0 and r['cash']['turns']==0)
 for a,v in r.items():
  ck(v['positive']<=v['offers'] and v['false_positive']<=v['positive'])
  ck(v['predictions']<=v['offers'] and v['common_count']<=v['predictions'])
 if name!='partition':ck(r['native_hard']==r['canonical_hard'])
 if name=='late_birth_negative_transfer':
  _,truth,_=E.world(7001,name);ck(np.allclose(truth[:,0],-truth[:,1]))
print(json.dumps({'status':'PASS_SYNTHETIC_SUPPORT_DIRECTED','checks':n,'actual_reads':0,'actual_runs':0,'real_orders':0},sort_keys=True))
