from decimal import Decimal as D
import hashlib,json
GRAMMAR='M12_S0_TYPED_BOOL_V1'
def need(x,m):
    if not x:raise ValueError(m)

def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()

def digest(x):return hashlib.sha256(canonical(x)).hexdigest()

def sha(b):return hashlib.sha256(b).hexdigest()

PRIM={'add':('n',['n','n']),'sub':('n',['n','n']),'abs':('n',['n']),'gt':('b',['n','n']),'lt':('b',['n','n']),'and':('b',['b','b']),'or':('b',['b','b']),'not':('b',['b'])}

TERMS={'body':('n','body'),'delta1':('n','delta1'),'delta5':('n','delta5'),'0.0':('n','0'),'1.0':('n','1'),'-1.0':('n','-1'),'False':('b',False),'True':('b',True)}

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

def contentid(ast):return digest({'grammar':GRAMMAR,'decision_ms':60000,'ast':ast})
