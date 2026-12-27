import json,hashlib,sys,os,time,copy,resource,runpy
from pathlib import Path
import numpy as np
from importlib.metadata import version
D=Path(__file__).resolve().parent;R=D.parent
PINS={'df-fr-034/evolution-a.json':'e868bec85dcabcfa7cb28952541e4ac53f6c5a39b786fcc2dd92555dd9a3891b','df-fr-032/native.py':'c338bef0edba1f0881dca99188b373892e0bbf011765d19ba08a005ade88da61','df-fr-032/manifest.json':'75248976aa2033313fb90c036683a36835464eb6c70f74b1e39e88fbdbb56501','df-fr-032/actual.json':'e802c9048e6bf0278ab81420dbbb9226ce04f6edce4a25b17af0df0567c7f33a','df-fr-035/manifest.json':'8e39c77a6728d94dd46ad2411564c3407493187741695d3edc25f9a8b3dbb0f0','df-fr-035/first/actual.json':'3309744d06f0dc7ffcc7822c3fdff58fbf5e46f41ff199ba0b957e1471bb59f4'}
START=1735862400000;POLICY={'cash8':10**13,'depth_lot':2000,'half_spread_cents':5,'fee_per_thousand':1,'price_lo':900,'price_hi':1100,'lot_unit':'.001 BTC','quote_unit':'1e-8 USDT','min_notional8':10**9,'sizing':'10% equity when flat; all held BTC when exiting','liquidity':'persist per case,side,price'}
REASONS=('WARMUP','HOLD_POSITION','FLAT','ZERO_SIZE','MIN_NOTIONAL','CASH_BUDGET','INVENTORY','OK');FIELDS=('signal','reason','action','cash_before8','base_before_lot','requested_lot','filled_lot','price_cents','fee8','remaining_lot','consumed_before_lot','available_lot','cash_after8','base_after_lot')
def need(v,m):
 if not v:raise ValueError(m)
def enc(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(x):return sha(enc(x))
def pinned(p,h):
 need(not p.is_symlink(),'SYMLINK');b=p.read_bytes();need(sha(b)==h,'PIN');return b
def src(n):return json.loads(pinned(R/n,PINS[n]))
def save(path,x):
 with Path(path).open('xb') as f:f.write(enc(x));f.flush();os.fsync(f.fileno())
def bound(n):
 max_cash=10**13+n*2000*110005*1000;max_w=max_cash//(900*1000000);max_prod=max_w*110005*1001
 need(1<=n<=100005 and max(max_cash,max_prod,n*2000*110005,10**13)<(1<<63)-1,'INT64_BOUND');return {'max_cash8':max_cash,'max_requested_lot':max_w,'max_gross8':max_prod}
def rows(seed,n=100005):
 i=np.arange(n,dtype=np.int64);f=seed%4
 if f==0:c=np.full(n,950+seed%101,dtype=np.int64)
 elif f==1:c=950+100-np.abs((i+seed%200)%200-100)
 elif f==2:c=1000+40-np.abs((i+seed%80)%80-40)-20+np.where(i%2,1,-1)*(1+seed%7)
 else:c=np.random.Generator(np.random.PCG64(seed)).integers(900,1101,size=n,dtype=np.int64)
 o=np.r_[c[0],c[:-1]];t=START+i*60000;return np.column_stack((t,t+59999,t+60000,o,np.maximum(o,c)+1,np.minimum(o,c)-1,c,np.full(n,3125,dtype=np.int64))).astype('<i8',copy=False)
def ast_count(a,t='b',d=0):
 need(type(a)is list and a and d<=4,'AST');n=a[0]
 if n=='term':need(len(a)==3 and a[1]==t and ((t=='b' and type(a[2]) is bool) or (t=='n' and type(a[2]) is str and a[2] in ('body','delta1','delta5','0','1','-1'))),'TERM');return 1
 ops={'add':('n','nn'),'sub':('n','nn'),'abs':('n','n'),'lt':('b','nn'),'gt':('b','nn'),'and':('b','bb'),'or':('b','bb'),'not':('b','b')};need(n in ops,'OP');out,ins=ops[n];need(t==out and len(a)==len(ins)+1,'TYPE');k=1+sum(ast_count(v,i,d+1) for v,i in zip(a[1:],ins));need(k<=31,'SIZE');return k
def astid(a):ast_count(a);return digest({'grammar':'M12_S0_TYPED_BOOL_V1','decision_ms':60000,'ast':a})
def build():
 need(version('numpy')=='2.3.5','NUMPY');a=src('df-fr-034/evolution-a.json');ids=a['final'][:10];need(len(ids)==len(set(ids))==10,'COHORT');cand={x['id']:x['ast'] for x in a['candidates']};need(all(astid(cand[i])==i for i in ids),'AST_ID');variants=[];closes=[];opens=[]
 for seed in range(40000,40100):
  r=rows(seed);need(r.shape==(100005,8) and np.all((r[:,6]>=900)&(r[:,6]<=1100)),'PRICE');variants.append({'seed':seed,'family':['flat','trend_reversal','alternating_walk','pcg64'][seed%4],'rows_sha':sha(r.tobytes(order='C'))});closes.append(r[:,6].copy());opens.append(r[:,3].copy())
 cases=[]
 for i in ids:
  for v in variants:
   b={'schema':'DF-FR040/1','candidate':i,'seed':v['seed'],'family':v['family'],'ast_sha':digest(cand[i]),'rows_sha':v['rows_sha'],'policy':POLICY,'bars':100005};cases.append({**b,'case_id':digest(b)})
 need(len(cases)==len({x['case_id'] for x in cases})==1000,'CASE_COUNT');manifest={'schema':'DF-FR040/1','numpy':'2.3.5','source_pins':PINS,'generator_sha':sha(Path(__file__).read_bytes()),'start_ms':START,'row_codec':'<i8 C [open_ms,close_ms,event_ms,O,H,L,C,volume_milli]; trailing fields fixed 0,0,0,0','families':{'flat':'950+seed%101','trend_reversal':'950+100-abs((i+seed%200)%200-100)','alternating_walk':'1000+40-abs((i+seed%80)%80-40)-20+(-1 if even else 1)*(1+seed%7)','pcg64':'numpy2.3.5 Generator(PCG64(seed)).integers(900,1101,dtype=int64)'},'policy':POLICY,'bounds':bound(100005),'bars':100005,'warmup':5,'valid_per_case':100000,'candidates':[{'id':i,'ast':cand[i]} for i in ids],'variants':variants,'unique_row_hashes':len({v['rows_sha'] for v in variants}),'cases':cases}
 return manifest,np.stack(closes),np.stack(opens)
def signals(ast,c,o):
 ast_count(ast);need(c.shape==o.shape and c.ndim==2 and np.all((c>=900)&(c<=1100)) and np.all((o>=900)&(o<=1100)),'FEATURE_BOUNDS');f={'body':c[:,5:]-o[:,5:],'delta1':c[:,5:]-c[:,4:-1],'delta5':c[:,5:]-c[:,:-5]}
 def calc(x):
  op=x[0]
  if op=='term':return x[2] if x[1]=='b' else f[x[2]] if x[2] in f else int(x[2])
  q=[calc(v) for v in x[1:]];return {'add':np.add,'sub':np.subtract,'abs':np.abs,'lt':np.less,'gt':np.greater,'and':np.logical_and,'or':np.logical_or,'not':np.logical_not}[op](*q)
 v=np.broadcast_to(calc(ast),(c.shape[0],c.shape[1]-5));need(v.dtype==np.bool_,'SIGNAL_TYPE');out=np.full(c.shape,-1,dtype=np.int8);out[:,5:]=v;return out
def state(n):return np.full(n,10**13,dtype=np.int64),np.zeros(n,dtype=np.int64),np.zeros((n,2,201),dtype=np.int64)
def step(st,c,s):
 cash,base,cons=st;n=len(c);idx=np.arange(n);need(np.all((c>=900)&(c<=1100)) and np.all((s>=-1)&(s<=1)),'STEP_INPUT');need(np.all(cash>=0) and np.all((base>=0)&(base<=2000)),'STATE');cb=cash.copy();bb=base.copy();buy=(s==1)&(base==0);sell=(s==0)&(base>0);side=np.where(buy,0,1);w=np.where(buy,cash//(c*1000000),base);px=c*100+np.where(buy,5,-5);candidate=buy|sell;reason=np.where(s<0,0,np.where(s==1,1,2));reason=np.where(candidate,3,reason);notional=w*px*1000;ok=candidate&(w>0);reason=np.where(ok,4,reason);ok&=notional>=10**9;reason=np.where(ok&buy,5,reason);reason=np.where(ok&sell,6,reason);ok&=(~buy)|(w*px*1001<=cash);ok&=(~sell)|(w<=base);reason=np.where(ok,7,reason)
 prev=cons[idx,side,c-900];need(np.all((prev>=0)&(prev<=2000)),'CONSUMPTION');available=2000-prev;q=np.where(ok,np.minimum(w,available),0);cons[idx,side,c-900]+=q;fee=q*px;money=q*px*1000;action=np.where(ok,np.where(buy,1,-1),0);cash+=(np.where(buy,-money,money)-fee);base+=q*action
 need(np.all(cash>=0) and np.all((base>=0)&(base<=2000)),'POST_STATE');zero=np.zeros(n,dtype=np.int64);return np.stack((s,reason,action,cb,bb,np.where(ok,w,zero),q,np.where(ok,px,zero),fee,np.where(ok,w-q,zero),np.where(ok,prev,zero),np.where(ok,available,zero),cash,base),axis=1).astype('<i8',copy=False)
if __name__=='__main__':
 os.umask(0o077);need(len(sys.argv)==3 and sys.argv[1]=='prepare','ARGS');need(not os.path.lexists(sys.argv[2]),'OUTPUT_EXISTS');t=time.monotonic_ns();m,_,_=build();save(sys.argv[2],m);print(json.dumps({'manifest_sha':digest(m),'cases':len(m['cases']),'unique_rows':m['unique_row_hashes'],'prep_ns':time.monotonic_ns()-t},sort_keys=True))
