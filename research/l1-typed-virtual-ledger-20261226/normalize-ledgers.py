"""Research-only typed view of previously persisted private ledger experiments.
No network, real accounts or trading. All per-event records remain private.
"""
import argparse,json,sqlite3,hashlib
from collections import Counter
from fractions import Fraction as F
from pathlib import Path
SCOPES={
 'HL_BASE':('df-fr-hydromancer-book-private/native-virtual-account.sqlite','HYPERLIQUID','PRIOR_BOOK_MID_PROXY','BOOK_MID_PROXY','STATIC_VISIBLE_BOOK_PROXY',1472),
 'HL_BUDGET':('df-fr-hydromancer-book-private/native-virtual-account-guarded.sqlite','HYPERLIQUID','PRIOR_BOOK_MID_PROXY','BOOK_MID_PROXY','STATIC_VISIBLE_BOOK_PROXY',1472),
 'BN_HOURLY':('df-fr-binance-official-private/um-virtual-account.sqlite','BINANCE_USDM','OFFICIAL_ASSOCIATED_FUNDING_MARK','OFFICIAL_HOURLY_MARK','HOUR_OPEN_PROXY',25920)}
TRACE_PIN='7a3ca95c4d70ad999fa768f1e37bad26e26229e0c7f080f03c4c25405e94dc5b'
def check_coverage(trace,qty,remaining):
 _,_,reason,rs,als,vs,xs=trace
 req,allowed,executed=map(F,(rs,als,xs));visible=F(vs) if vs is not None else None
 if not (0<=executed<=allowed<=req and executed==abs(qty) and remaining==req-executed):raise ValueError('COVERAGE_ARITHMETIC')
 if visible is None:
  if not(reason=='UNCHANGED' and req==allowed==executed==0):raise ValueError('MISSING_BOOK')
 else:
  if visible<0 or executed!=min(allowed,visible):raise ValueError('BOOK_ARITHMETIC')
  expected='BUDGET_AND_BOOK' if allowed<req and visible<allowed else 'BUDGET' if allowed<req else 'BOOK' if visible<allowed else 'FULL_PROXY'
  if reason!=expected:raise ValueError('COVERAGE_REASON')
 return reason
def check_basis(scope,venue,funding,valuation,price):
 cfg=SCOPES.get(scope)
 if not cfg or cfg[1:5]!=(venue,funding,valuation,price):raise ValueError('REFERENCE_BINDING')
def run(root,out):
 trace_path=root/'df-fr-hydromancer-book-private/guarded-v3-coverage-private.json';raw=trace_path.read_bytes();assert hashlib.sha256(raw).hexdigest()==TRACE_PIN
 tr={tuple(x[:2]):x for x in json.loads(raw)};assert len(tr)==704
 db=sqlite3.connect(out);db.execute('pragma synchronous=FULL')
 db.execute('create table if not exists event(scope text,scenario text,seq integer,time_ns integer,event_kind text,venue text,funding_basis text,valuation_basis text,execution_basis text,coverage_reason text,mark text,qty text,notional text,fee text,fund text,pos text,cash text,equity text,remainder text,primary key(scope,scenario,seq))')
 new=dup=0;summaries={};seen_trace=set()
 with db:
  for scope,(path,venue,fundbasis,valbasis,pricebasis,expected_count) in SCOPES.items():
   check_basis(scope,venue,fundbasis,valbasis,pricebasis)
   src=sqlite3.connect((root/path).resolve().as_uri()+'?mode=ro',uri=True)
   assert src.execute('pragma integrity_check').fetchone()==('ok',)
   fields='scenario,seq,ts,kind,mark,qty,notional,fee,funding,pos,cash,equity'+(',remainder' if scope.startswith('HL') else '')
   seen=0;reasons=Counter();kinds=Counter();last={};accounts={}
   for source in src.execute('select '+fields+' from ledger order by scenario,seq'):
    key,n,t,kind,m,q,notional,fee,flow,pos,cash,equity=source[:12];rem=source[12] if len(source)>12 else None
    tns=t if scope.startswith('HL') else t*10**6
    assert n==last.get(key,(-1,-1))[0]+1 and tns>=last.get(key,(-1,-1))[1];last[key]=(n,tns)
    assert kind in ((0,1,2) if scope.startswith('HL') else (0,1))
    label={0:'FUNDING',1:'TARGET_OR_VALUATION',2:'FINAL_VALUATION'}[kind]
    qf,fee_f,flow_f=F(q),F(fee),F(flow)
    assert fee_f>=0 and (kind==0 or flow_f==0) and (kind==1 or qf==F(notional)==fee_f==0)
    if key not in accounts:accounts[key]=(F(key.split(':')[1]) if scope.startswith('HL') else F(key.split(':')[0]),F(0))
    c,p=accounts[key];c+=-F(notional)-fee_f+flow_f;p+=qf
    assert p==F(pos) and abs(c-F(cash))<=F('1e-30') and abs(c+p*F(m)-F(equity))<=F('1e-30');accounts[key]=(c,p)
    reason='NOT_APPLICABLE'
    if kind==1:
     if scope=='HL_BUDGET':
      k=(key,n);reason=check_coverage(tr[k],qf,F(rem));seen_trace.add(k)
     elif scope=='HL_BASE':
      reason='FULL_PROXY' if qf and F(rem)==0 else 'UNSPECIFIED_REMAINDER' if F(rem)>0 else 'UNCHANGED'
     else:reason='NO_DEPTH_PRICE_PROXY' if qf else 'NO_EXECUTION'
    # Explicitly mark unknown as not applicable; never convert candle data to book evidence.
    fref=fundbasis if kind==0 else 'NOT_APPLICABLE'
    vref=fundbasis if kind==0 else valbasis
    exref=pricebasis if kind==1 and qf else 'NOT_APPLICABLE'
    record=(scope,key,n,tns,label,venue,fref,vref,exref,reason,m,q,notional,fee,flow,pos,cash,equity,rem)
    old=db.execute('select * from event where scope=? and scenario=? and seq=?',record[:3]).fetchone()
    if old:assert old==record;dup+=1
    else:db.execute('insert into event values('+','.join('?'*len(record))+')',record);new+=1
    reasons[reason]+=1;kinds[label]+=1;seen+=1
   assert seen==expected_count and len(accounts)==32;src.close()
   summaries[scope]=dict(venue=venue,scenarios=len(accounts),events=seen,event_kinds=dict(kinds),coverage_reasons=dict(reasons),funding_reference=fundbasis,nonfunding_reference=valbasis,execution_reference=pricebasis)
  assert seen_trace==set(tr)
  assert db.execute('select count(*) from event').fetchone()[0]==sum(x['events'] for x in summaries.values())
 assert db.execute('pragma integrity_check').fetchone()==('ok',);db.close()
 # Negative controls exercise the real validators without mutating source.
 rejects=0;good=list(next(x for x in tr.values() if x[2]=='BUDGET'));qty=F(good[-1]);rem=F(good[3])-qty
 for mutate in ((2,'FULL_PROXY'),(4,'-1'),(5,None),(6,'99999999')):
  bad=good.copy();bad[mutate[0]]=mutate[1]
  try:check_coverage(bad,qty,rem)
  except ValueError:rejects+=1
  else:raise AssertionError('invalid coverage accepted')
 for scope,venue,fund,val,px in [('HL_BUDGET','BINANCE_USDM','PRIOR_BOOK_MID_PROXY','BOOK_MID_PROXY','STATIC_VISIBLE_BOOK_PROXY'),('HL_BASE','HYPERLIQUID','OFFICIAL_ASSOCIATED_FUNDING_MARK','BOOK_MID_PROXY','STATIC_VISIBLE_BOOK_PROXY'),('BN_HOURLY','BINANCE_USDM','OFFICIAL_ASSOCIATED_FUNDING_MARK','OFFICIAL_HOURLY_MARK','STATIC_VISIBLE_BOOK_PROXY')]:
  try:check_basis(scope,venue,fund,val,px)
  except ValueError:rejects+=1
  else:raise AssertionError('invalid metadata accepted')
 return dict(status='L1_TYPED_LEDGER_READ_MODEL',new=new,duplicate=dup,scopes=summaries,negative_rejections=rejects,coverage_trace_checks=len(seen_trace),real_orders=0,limits='No actual fills, strategy qualification, exact Hyperliquid oracle price or continuous margin/risk validation. Read model only.')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('out',type=Path);a=p.parse_args();print(json.dumps(run(a.root,a.out),indent=2,sort_keys=True))
