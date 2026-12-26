"""M12 S0: bounded typed GP candidate lineage on fixed synthetic bars. No orders or returns."""
import copy,hashlib,json,operator,os,random,runpy,sys,tempfile
from pathlib import Path
from decimal import Decimal as D
from importlib.metadata import version
from deap import gp,tools,base
ROOT=Path(__file__).resolve().parents[1]
def need(x,m):
    if not x:raise ValueError(m)
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def digest(x):return hashlib.sha256(canonical(x)).hexdigest()
def sha(b):return hashlib.sha256(b).hexdigest()
need(version('deap')=='1.4.3' and version('numpy')=='2.3.5','VERSIONS')
p=ROOT/'df-fr-012/store.py';need(sha(p.read_bytes())=='999ea1a0e6ffe119ca559a1ba08301991b21ff316a094ba1529276e212fd1160','STORE_PIN')
S=runpy.run_path(str(p))
ROW='eaac242b398f9d6c957e2155f1a0bc0bf15a15fc175fc92af35c6510b819f04f';MAN='471cee6fb986028bbe7d5c4376e35d9105898212066098451ad373fecf39ce8c'
SEED=7215;GRAMMAR='M12_S0_TYPED_BOOL_V1';START=S['START']
pset=gp.PrimitiveSetTyped('MAIN',[float,float,float],bool)
pset.renameArguments(ARG0='body',ARG1='delta1',ARG2='delta5')
for fn,types,ret,name in [(operator.add,[float,float],float,'add'),(operator.sub,[float,float],float,'sub'),(abs,[float],float,'abs'),(operator.gt,[float,float],bool,'gt'),(operator.lt,[float,float],bool,'lt'),(operator.and_,[bool,bool],bool,'and'),(operator.or_,[bool,bool],bool,'or'),(operator.not_,[bool],bool,'not')]:
    pset.addPrimitive(fn,types,ret,name=name)
for v in (0.,1.,-1.):pset.addTerminal(v,float)
for v in (False,True):pset.addTerminal(v,bool)
PRIM={'add':('n',['n','n']),'sub':('n',['n','n']),'abs':('n',['n']),'gt':('b',['n','n']),'lt':('b',['n','n']),'and':('b',['b','b']),'or':('b',['b','b']),'not':('b',['b'])}
TERMS={'body':('n','body'),'delta1':('n','delta1'),'delta5':('n','delta5'),'0.0':('n','0'),'1.0':('n','1'),'-1.0':('n','-1'),'False':('b',False),'True':('b',True)}
class Fitness(base.Fitness):weights=(-1.0,1.0)
class Individual(gp.PrimitiveTree):
    def __init__(self,x):super().__init__(x);self.fitness=Fitness()
def ast_tree(tree):
    need(1<=len(tree)<=31,'SIZE')
    def take(i,expected,d):
        need(d<=4 and i<len(tree),'DEPTH_OR_LENGTH')
        node=tree[i];i+=1
        if node.arity:
            need(node.name in PRIM,'PRIMITIVE')
            t,args=PRIM[node.name];need(t==expected and len(args)==node.arity and node.ret is (bool if t=='b' else float),'TYPE')
            ch=[]
            for a in args:
                q,i=take(i,a,d+1);ch.append(q)
            return [node.name,*ch],i
        key=str(node.value)
        need(key in TERMS,'TERMINAL');t,v=TERMS[key]
        need(t==expected and node.ret is (bool if t=='b' else float),'TYPE')
        return ['term',t,v],i
    x,i=take(0,'b',0);need(i==len(tree),'TRAILING');return x
def validate_ast(x,expected='b',depth=0):
    need(type(x)is list and x and depth<=4,'AST_DEPTH')
    if x[0]=='term':
        need(len(x)==3 and x[1]==expected and ((expected=='b' and type(x[2])is bool) or (expected=='n' and type(x[2])is str and x[2] in ['body','delta1','delta5','0','1','-1'])),'BAD_TERMINAL')
        return 1
    need(x[0] in PRIM,'BAD_NODE');ret,types=PRIM[x[0]];need(ret==expected and len(x)==len(types)+1,'BAD_TYPE')
    count=1+sum(validate_ast(c,t,depth+1) for c,t in zip(x[1:],types));need(count<=31,'AST_SIZE');return count
def evaluate(x,features):
    if x[0]=='term':
        if x[1]=='b':return x[2]
        return features[x[2]] if x[2] in features else D(x[2])
    a=[evaluate(c,features) for c in x[1:]];op=x[0]
    if op=='add':v=a[0]+a[1]
    elif op=='sub':v=a[0]-a[1]
    elif op=='abs':v=abs(a[0])
    elif op=='gt':v=a[0]>a[1]
    elif op=='lt':v=a[0]<a[1]
    elif op=='and':v=a[0] and a[1]
    elif op=='or':v=a[0] or a[1]
    elif op=='not':v=not a[0]
    else:raise ValueError('NODE')
    if type(v)is D:need(v.is_finite() and abs(v)<=1000000,'NUMERIC_BOUND')
    return v
def features(rows):
    prev=None;out=[];max_seen=-1
    for i,r in enumerate(rows):
        need(r[:3]==[START+i*60000,START+(i+1)*60000-1,START+(i+1)*60000],'CLOCK')
        if prev is not None:need(r[2]-prev>=60000,'TIME_MIN')
        prev=r[2]
        if i<5:out.append(None);continue
        def get(j):
            nonlocal max_seen
            need(0<=j<=i,'FUTURE_READ');max_seen=max(max_seen,j)
            return rows[j]
        cur=get(i);old=get(i-1);lag=get(i-5)
        out.append({'body':D(cur[6])-D(cur[3]),'delta1':D(cur[6])-D(old[6]),'delta5':D(cur[6])-D(lag[6])})
        need(max_seen<=i,'FUTURE_READ')
    return out,max_seen
def signals(ast,ff):
    validate_ast(ast);seq=[None if f is None else evaluate(ast,f) for f in ff]
    need(all(v is None or type(v)is bool for v in seq),'SIGNAL_TYPE');return seq
def contentid(ast):return digest({'grammar':GRAMMAR,'decision_ms':60000,'ast':ast})
def execute(rows):
    random.seed(SEED);ff,max_read=features(rows);ledger=[];accepted={};seen=set();pop=[];history=tools.History()
    def add(tree,g,op,parents,err=None):
        aid=len(ledger)+1;r={'attempt':aid,'generation':g,'op':op,'parents':parents,'seed':SEED}
        try:
            if err:raise ValueError(err)
            ast=ast_tree(tree);n=validate_ast(ast);cid=contentid(ast)
            r.update(ast=ast,id=cid)
            if cid in seen:r.update(outcome='DUPLICATE',reason='STRUCTURAL_HASH');ledger.append(r);return None
            behavior=signals(ast,ff);r.update(outcome='ACCEPTED',reason=None,complexity=n,behavior_sha=digest(behavior),true_count=sum(v is True for v in behavior),warmup=sum(v is None for v in behavior))
            tree.fitness.values=(n,r['true_count']);tree.aid=aid;history.update([tree]);seen.add(cid);accepted[aid]=r;ledger.append(r);return tree
        except (ValueError,IndexError,TypeError,ArithmeticError) as exc:
            r.update(outcome='REJECTED',reason=str(exc)[:100]);ledger.append(r);return None
    for i in range(16):
        try:t=Individual(gp.genHalfAndHalf(pset,min_=1,max_=2));x=add(t,0,'GENERATE',[])
        except (IndexError,ValueError) as ex:x=add(None,0,'GENERATE',[],type(ex).__name__)
        if x is not None:pop.append(x)
    need(pop,'NO_INITIAL_POPULATION')
    for g in (1,2):
        kids=[]
        for _ in range(8):
            a,b=[random.choice(pop) for i in range(2)]
            u,v=copy.deepcopy(a),copy.deepcopy(b)
            if random.random()<0.5:
                try:
                    u,v=gp.cxOnePoint(u,v)
                    proposals=[(u,'CROSS',[a.aid,b.aid]),(v,'CROSS',[a.aid,b.aid])]
                except (IndexError,ValueError) as ex:
                    proposals=[(None,'CROSS',[a.aid,b.aid]),(None,'CROSS',[a.aid,b.aid])]
            else:
                proposals=[]
                for child,parent in [(u,a),(v,b)]:
                    try:
                        child,=gp.mutUniform(child,expr=lambda pset,type_:gp.genGrow(pset,min_=0,max_=2,type_=type_),pset=pset)
                        proposals.append((child,'MUTATE',[parent.aid]))
                    except (IndexError,ValueError):proposals.append((None,'MUTATE',[parent.aid]))
            for t,op,pa in proposals:
                q=add(t,g,op,pa,'DEAP_OPERATOR_REJECT' if t is None else None)
                if q is not None:kids.append(q)
        candidates=pop+kids;pop=tools.selNSGA2(candidates,min(16,len(candidates)))
    count={k:sum(r['outcome']==k for r in ledger) for k in ['ACCEPTED','DUPLICATE','REJECTED']}
    need(len(ledger)==48 and sum(count.values())==48,'ATTEMPT_ACCOUNTING')
    result={'grammar':GRAMMAR,'seed':SEED,'attempts':ledger,'counts':count,'selection':[x.aid for x in pop],'history_entries':len(history.genealogy_history),'max_read_index':max_read,'observations_per_candidate':len(ff),'checkpoint_resume':'NOT_RUN','orders_created':0,'pnl':'NOT_RUN','fixture':ROW}
    audit(result)
    return result
def audit(r):
    a=r['attempts'];need([x['attempt'] for x in a]==list(range(1,len(a)+1)) and len(a)==48,'LEDGER')
    known={};ids=set()
    for x in a:
        need(all(y in known and y<x['attempt'] for y in x['parents']),'LINEAGE')
        if x['outcome']=='ACCEPTED':
            need(contentid(x['ast'])==x['id'] and x['id'] not in ids,'ID');known[x['attempt']]=x;ids.add(x['id'])
        elif x['outcome']=='DUPLICATE':need(x['id'] in ids,'DUPLICATE_LEDGER')
        else:need(x['outcome']=='REJECTED','OUTCOME')
    need(all(y in known for y in r['selection']),'SELECTION')
    need(sum(r['counts'].values())==48 and r['counts']['ACCEPTED']==len(known),'COUNT')
def main():
    with tempfile.TemporaryDirectory(dir=ROOT/'df-fr-015') as td:
        d=Path(td);d.chmod(0o700);db=d/'fixed.db';S['init'](db);S['ingest'](db,S['fixture']());m,rows=S['read'](db)
        need(digest(m)==MAN and digest(rows)==ROW,'FIXTURE_AUTHORITY')
        a=execute(rows);b=execute(rows);need(canonical(a)==canonical(b),'REPRODUCIBILITY')
        accepted=[r for r in a['attempts'] if r['outcome']=='ACCEPTED']
        changed=copy.deepcopy(rows)
        for i in range(701,len(changed)):
            changed[i][6]=changed[i][4]
        ff,_=features(rows);alter,_=features(changed)
        for r in accepted:need(signals(r['ast'],ff)[:701]==signals(r['ast'],alter)[:701],'PREFIX_INVARIANCE')
        controls=[]
        def reject(k,f):
            try:f()
            except (ValueError,TypeError,ArithmeticError):controls.append(k);return
            raise AssertionError(k)
        reject('unknown_node',lambda:validate_ast(['evil']))
        reject('wrong_type',lambda:validate_ast(['gt',['term','b',True],['term','n','0']]))
        reject('deep_ast',lambda:validate_ast(['not',['not',['not',['not',['not',['term','b',True]]]]]]))
        reject('bad_terminal',lambda:validate_ast(['gt',['term','n','future'],['term','n','0']]))
        q=copy.deepcopy(rows);q[6][2]-=1;reject('wrong_clock',lambda:features(q))
        q=copy.deepcopy(a);q['attempts'][-1]['parents']=[48];reject('lineage_cycle',lambda:audit(q))
        need(a['counts']['DUPLICATE']>0,'DUPLICATE_CONTROL')
        need(all(r['warmup']==5 for r in accepted),'WARMUP');controls+=['duplicate_ledger','warmup_na','same_seed_exact','future_suffix_prefix']
        distinct=len(set(r['behavior_sha'] for r in accepted))
        print(json.dumps({'status':'PASS_SYNTHETIC_CANDIDATE_GENERATION_AND_SCREENING_ONLY' if len(accepted)>=2 and distinct>=2 else 'HOLD_DIVERSITY','ledger':a,'ledger_sha256':digest(a),'distinct_structures':len(accepted),'distinct_behavior_fingerprints':distinct,'nonconstant_behaviors':sum(0<r['true_count']<996 for r in accepted),'controls':controls,'fixture_rows':len(rows),'actual_market_data':False},sort_keys=True))
if __name__=='__main__':
    os.umask(0o077)
    try:main()
    except Exception as e:print(json.dumps({'status':'HOLD','error':type(e).__name__,'message':str(e)[:200]}));sys.exit(2)
