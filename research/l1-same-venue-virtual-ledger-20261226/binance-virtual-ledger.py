"""L1 research ledger: official same-market traded and mark OHLC proxies,
official associated funding mark/rates, explicitly fictional execution/fees.
"""
from decimal import Decimal as D,localcontext,ROUND_DOWN
from fractions import Fraction as F
import json,hashlib,csv,io,zipfile,sqlite3
from pathlib import Path
P=Path(__file__).parent
pins={'um-BTCUSDT-1h-2026-11.zip':'bff684195a3c84ca028e84066ed5557bdc603546058e3ae449a09dbce296a758','um-BTC-mark-1h-Nov.zip':'d70aa5a282b213d105f073af96a99369a88b53c756c5acd790872acd139876d9','fundingRate-with-settled-mark.json':'725c75a01937c9f43fa5afae9d8a1637bb5185f84b445bfa982d3a0f69132072'}
def raw(n):
 b=(P/n).read_bytes();assert hashlib.sha256(b).hexdigest()==pins[n];return b
def bars(n):
 with zipfile.ZipFile(io.BytesIO(raw(n))) as z:
  r=list(csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0]))))
 assert len(r)==720
 k={int(x['open_time']):x for x in r};assert len(k)==720 and sorted(k)==list(range(min(k),max(k)+1,3600000))
 return k
def run():
 candle=bars('um-BTCUSDT-1h-2026-11.zip');marks=bars('um-BTC-mark-1h-Nov.zip');assert set(marks)==set(candle)
 api=json.loads(raw('fundingRate-with-settled-mark.json'));fund={x['fundingTime']:x for x in api};assert len(fund)==90 and all(x['symbol']=='BTCUSDT' and x['rateType']=='Regular' for x in api)
 start=min(candle);end=max(candle); rows=[];scenarios=[];counts=0
 with localcontext() as ctx:
  ctx.prec=45
  for capital in (1000,10000,100000,1000000):
   for policy in ('flat','fixed_long','fixed_short','lagged_direction'):
    for cost in (D('.0005'),D('.0025')):
     key=f'{capital}:{policy}:{cost}';cash=D(capital);pos=D(0);equity=peak=D(capital);dd=D(0);funding=fees=turnover=D(0);orders=0;active_funds=0
     schedule=[(t,1) for t in candle]+[(t,0) for t in fund];assert len(set(schedule))==810
     for seq,(t,kind) in enumerate(sorted(schedule)):
      prior_cash,prior_pos=cash,pos;qty=notional=fee=flow=D(0)
      if kind==0:
       x=fund[t];rate=D(x['fundingRate']);m=D(x['markPrice']);flow=-pos*m*rate;cash+=flow;funding+=flow;active_funds+=int(pos!=0)
      else:
       m=D(marks[t]['open']);ix=((t-start)//3600000)
       # Virtual proxy execution only at +1h after funding hour; avoid ambiguity.
       if ix%8==1 or t==end:
        assert all(abs(t-ft)>1000 for ft in fund)
        p=D(candle[t]['open']);target=D(0)
        if t!=end and ix>=49:
         direction=0
         if policy=='fixed_long':direction=1
         elif policy=='fixed_short':direction=-1
         elif policy=='lagged_direction':
          v=D(candle[t-2*3600000]['close']);old=D(candle[t-49*3600000]['close'])
          direction=1 if v>old else -1
         # Fixed fictional 10% initial-notional exposure, 1e-6 arithmetic grid, not historical exchange lot rule.
         target=(D(capital)*D('.1')*direction/p).quantize(D('.000001'),rounding=ROUND_DOWN)
        qty=target-pos;notional=qty*p;fee=abs(notional)*cost;cash-=notional+fee;pos+=qty;fees+=fee;turnover+=abs(notional);orders+=int(qty!=0)
      equity=cash+pos*m;assert equity==cash+pos*m and pos==prior_pos+qty and abs(cash-(prior_cash-notional-fee+flow))<=D('1e-30')
      peak=max(peak,equity);dd=max(dd,(peak-equity)/peak)
      rows.append((key,seq,t,kind,str(m),str(qty),str(notional),str(fee),str(flow),str(pos),str(cash),str(equity)))
     assert pos==0
     if policy=='flat':assert equity==D(capital) and fees==funding==turnover==0
     scenarios.append(dict(capital=capital,policy=policy,cost=str(cost),events=len(schedule),virtual_orders=orders,active_funding_events=active_funds,ending_equity=str(equity),funding=str(funding),fees=str(fees),max_event_drawdown=str(dd)))
 by={}
 for key,seq,t,kind,m,q,notional,fee,flow,pos,cash,equity in rows:
  c,p=by.get(key,(F(key.split(':')[0]),F(0)));c+=-F(notional)-F(fee)+F(flow);p+=F(q)
  assert abs(c-F(cash))<=F('1e-30') and p==F(pos) and abs(c+p*F(m)-F(equity))<=F('1e-30');counts+=1;by[key]=(c,p)
 db=sqlite3.connect(P/'um-virtual-account.sqlite');db.execute('pragma synchronous=FULL')
 db.execute('create table if not exists ledger(scenario text,seq integer,ts integer,kind integer,mark text,qty text,notional text,fee text,funding text,pos text,cash text,equity text,primary key(scenario,seq))')
 new=dup=0
 with db:
  for row in rows:
   old=db.execute('select * from ledger where scenario=? and seq=?',row[:2]).fetchone()
   if old:assert old==row;dup+=1
   else:db.execute('insert into ledger values(?,?,?,?,?,?,?,?,?,?,?,?)',row);new+=1
 assert db.execute('select count(*) from ledger').fetchone()[0]==len(rows) and db.execute('pragma integrity_check').fetchone()==('ok',);db.close()
 return dict(status='L1_REAL_REFERENCE_VIRTUAL_LEDGER',pins=pins,scenarios=scenarios,independent_fraction_checks=counts,new=new,duplicate=dup,real_orders=0,limitations=['hour-open fictional execution, no actual depth, slippage or fills','fee assumptions 5/25 bps','official associated funding marks and exact reported times, hypothetical position','hourly mark risk sampling, no liquidation or margin simulation','historical availability not established, no strategy qualification'])
if __name__=='__main__':print(json.dumps(run(),indent=2,sort_keys=True))
