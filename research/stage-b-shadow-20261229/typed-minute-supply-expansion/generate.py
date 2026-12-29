import json,hashlib,random,copy,math
from pathlib import Path
from decimal import Decimal,Context,localcontext
from collections import Counter
from deap import gp
from df_fr_runtime import typed_rank_generator as G,typed_rank_contract as C
R=Path(__file__).resolve().parent
P=Path.home()/'df-fr-wide-shadow-seeds-20261229-private/candidate-seeds.json'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def need(v,m):
 if not v:raise ValueError(m)
need(sha(P)=='029cc1099e93a69741486885f02f0e3258c87ff64c81d7ec5548dd793634c902','SEED_PIN')
need(sha(Path(G.__file__))=='6f407641fe2fb2108a8ee7e3dc4abb977dd82281f7dd0ac212a798e4fef734ed','GENERATOR_PIN')
need(sha(Path(C.__file__))=='8e3400b1da165da973e1484edb79cac87fa8112c0f1619a77c6f9eafeef06baa','CONTRACT_PIN')
old=json.loads(P.read_bytes())['rows']
def expr(a):
 if a[0]=='term':
  return str(a[2]) if a[1]=='b' or a[2] in ('body','delta1','delta5') else a[2]+'.0'
 return a[0]+'('+','.join(expr(x) for x in a[1:])+')'
def unit(a):
 return not(a[0]=='term' and a[1]=='n' and a[2] in ('1','-1')) and (a[0]=='term' or all(unit(x) for x in a[1:]))
def fixture(mode):
 out=[];prev=100
 for i in range(64):
  if mode==0:c=100+2*i if i<30 else 159-2*(i-29);o=prev+(i%3)-1
  elif mode==1:c=100+((i*13)%17)-8;o=prev+(i%5)-2
  else:c=100+((i*i*7)%29)-14;o=prev+((i*3)%7)-3
  out.append([G.START+i*60000,G.START+(i+1)*60000-1,G.START+(i+1)*60000,o,max(o,c)+2,min(o,c)-2,c]);prev=c
 return out
scenes=[fixture(i) for i in range(3)]
ff=[G.features(r)[0] for r in scenes]
def behavior(ast):
 with localcontext(Context(prec=100)):
  return [G.signals(ast,x) for x in ff]
def id_(a):
 cid=G.contentid(a);need(cid==C.astid(a) and G.validate_ast(a)==C.ast_count(a),'NATIVE_ID')
 return cid
old_ids={x['native_candidate_id'] for x in old};old_behavior=set();parents=[]
for x in old:
 a=x['ast'];need(unit(a) and id_(a)==x['native_candidate_id'],'PARENT')
 tree=gp.PrimitiveTree.from_string(expr(a),G.pset);need(G.ast_tree(tree)==a,'PARENT_TREE')
 parents.append((x['native_candidate_id'],tree));old_behavior.add(G.digest(behavior(a)))
def proposed(arm):
 rngseed=392841 if arm=='native_random' else 392842
 random.seed(rngseed);out=[]
 if arm=='native_random':
  for _ in range(32):
   try:out.append((G.Individual(gp.genHalfAndHalf(G.pset,min_=1,max_=2)),'RANDOM',[]))
   except (IndexError,ValueError):out.append((None,'RANDOM',[]))
 else:
  for _ in range(8):
   a,b=random.choice(parents),random.choice(parents)
   try:u,v=gp.cxOnePoint(copy.deepcopy(a[1]),copy.deepcopy(b[1]))
   except (IndexError,ValueError):u=v=None
   out.extend([(u,'CROSS',[a[0],b[0]]),(v,'CROSS',[a[0],b[0]])])
  for _ in range(16):
   a=random.choice(parents)
   try:u,=gp.mutUniform(copy.deepcopy(a[1]),expr=lambda pset,type_:gp.genGrow(pset,min_=0,max_=2,type_=type_),pset=G.pset)
   except (IndexError,ValueError):u=None
   out.append((u,'MUTATE',[a[0]]))
 need(len(out)==32,'ATTEMPT_BUDGET')
 return out
def execute(arm):
 seen=set(old_ids);beh=set(old_behavior);ledger=[];kept=[];checks=0
 for i,(t,op,pa) in enumerate(proposed(arm),1):
  rec={'arm':arm,'attempt':i,'operation':op,'parent_ids':pa}
  if t is None:rec['status']='OPERATOR_REJECT'
  else:
   try:
    a=G.ast_tree(t);cid=id_(a);rec.update(ast=a,candidate_id=cid)
    if not unit(a):rec['status']='UNBOUND_NUMERIC_CONSTANT'
    elif cid in seen:rec['status']='STRUCTURAL_DUPLICATE'
    else:
     seen.add(cid);b=behavior(a);bh=G.digest(b);rec['synthetic_behavior_sha256']=bh
     if bh in beh:rec['status']='FIXTURE_BEHAVIOR_DUPLICATE'
     else:
      beh.add(bh);rec['status']='RETAINED_RESEARCH_ONLY'
      for j,rows in enumerate(scenes):
       for n in (6,13,31,63):
        need(G.signals(a,G.features(rows[:n])[0])==b[j][:n],'CAUSAL_PREFIX');checks+=1
       scaled=[None if z is None else {k:v*Decimal(7) for k,v in z.items()} for z in ff[j]]
       need(G.signals(a,scaled)==b[j],'POSITIVE_SCALE_PARITY');checks+=1
      kept.append({'candidate_id':cid,'ast':a,'parent_ids':pa,'operation':op,'attempt':i,'arm':arm,'scope':'RESEARCH_ONLY_RETAINED','qualification':'NOT_EVALUATED','timeframe_seconds':60,'minimum_closed_warmup':6,'market_domain':'SPOT_STYLE_LONG_CASH_REFERENCE_ONLY','unit_semantics':'ZERO_ONLY_HOMOGENEOUS_PRICE_DIFFERENCES','synthetic_behavior_sha256':bh})
   except (ValueError,IndexError,TypeError,ArithmeticError) as e:
    if str(e) in ('CAUSAL_PREFIX','POSITIVE_SCALE_PARITY'):raise
    rec['status']='NATIVE_AST_REJECT'
  ledger.append(rec)
 need(len(ledger)==32,'ATTEMPT_BUDGET')
 return ledger,kept,checks
def main():
 allr=[];arms={};checks=0
 for arm in ('native_random','seed_structural_variation'):
  l,k,q=execute(arm);allr.extend(l);arms[arm]=k;checks+=q
 # Cross-arm dedup for proposal only; retain full arm accounting.
 uniq={};beh=set(old_behavior)
 for arm,k in arms.items():
  for x in k:
   if x['candidate_id'] not in uniq and x['synthetic_behavior_sha256'] not in beh:
    uniq[x['candidate_id']]=x;beh.add(x['synthetic_behavior_sha256'])
 for name,obj in [('attempts.json',allr),('candidate-material.json',{'schema':'df-fr/research-typed-expansion-material/v1','protocol_sha256':sha(R/'protocol.json'),'prior_seed_sha256':sha(P),'entries':list(uniq.values()),'old_seed_ids':sorted(old_ids),'scope':'RESEARCH_PROPOSAL_ONLY_NO_FORMAL_ADMISSION','live_consumer_connected':False,'real_orders':0})]:
  with (R/name).open('x') as f:json.dump(obj,f,sort_keys=True)
 out={'status':'PASS_NATIVE_EQUAL_ATTEMPT_STRUCTURAL_SUPPLY_ONLY','attempts_per_arm':32,'counts':{a:dict(Counter(r['status'] for r in allr if r['arm']==a)) for a in arms},'retained_per_arm':{a:len(k) for a,k in arms.items()},'cross_arm_unique_new_fixture_behaviors':len(uniq),'old_seed_count':len(old),'causal_scale_checks':checks,'real_market_rows':0,'economic_scoring':False,'new_get':0,'real_orders':0,'formal_qualification':'NOT_EVALUATED','live_consumer_connected':False}
 with (R/'technical.json').open('x') as f:json.dump(out,f,sort_keys=True)
 print(json.dumps(out,sort_keys=True))
if __name__=='__main__':main()
