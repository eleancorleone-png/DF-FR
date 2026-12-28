#!/usr/bin/env python3
import json, hashlib, datetime as dt, re, stat, sys, collections, urllib.parse
from pathlib import Path
from fractions import Fraction as F
from decimal import Decimal
n=0; bad=collections.Counter()
def check(v,k):
 global n
 n+=1
 if not v:bad[k]+=1
def need(v,k):
 check(v,k)
 if not v:raise ValueError(k)
def sha(x):return hashlib.sha256(x).hexdigest()
def raw(p):
 need(p.is_file() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o600,'private_file')
 return p.read_bytes()
def date(x):
 need(isinstance(x,str) and re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}',x) is not None,'date_encoding')
 return dt.date.fromisoformat(x)
def money(cents):return f'{cents//100}.{cents%100:02d}'
def main(root):
 p=root/'actual'
 for x in (root,p):need(x.is_dir() and not x.is_symlink() and stat.S_IMODE(x.stat().st_mode)==0o700,'private_directory')
 pins={'auctions.raw':(65740,'94ad22ea0f113a790ff0feec54dcf6926240c2e0f10b484cd12691e4076e42b9'),'aggregate.json':(1422,'cfccf555a4d63ce7507a04f29729bde97a4cbde344face791c20ff9ffb22464f'),'receipt.json':(None,'9e1ade377e7420b697d59bcb2ec09a25017636174f8532ab9fa63fdc98cfd500'),'attempt.json':(None,'e82f59258c3e977274bd963f976b913b34dcce933e335043f2c6dfc5c312609a')}
 files={}
 for name,(size,h) in pins.items():
  b=raw(p/name);need((size is None or len(b)==size) and sha(b)==h,'file_pin');files[name]=json.loads(b)
 a=files['attempt.json'];r=files['receipt.json'];agg=files['aggregate.json']
 need(a['attempt']==1 and dt.datetime.fromisoformat(a['start'])<=dt.datetime.fromisoformat(r['received_at']),'request_clock')
 url=urllib.parse.urlsplit(a['url'])
 need((url.scheme,url.netloc,url.path,url.fragment)==('https','api.fiscaldata.treasury.gov','/services/api/fiscal_service/v1/accounting/od/auctions_query',''),'endpoint')
 fields=('record_date','cusip','security_type','security_term','auction_date','issue_date','maturity_date','price_per100')
 need(urllib.parse.parse_qs(url.query)=={'fields':[','.join(fields)],'filter':['issue_date:gte:2017-01-01,issue_date:lte:2019-12-31,security_type:eq:Bill,security_term:in:(13-Week,26-Week)'],'sort':['issue_date,security_term,auction_date,cusip'],'format':['json'],'page[number]':['1'],'page[size]':['1000']},'query')
 need(r['status']==200 and r['bytes']==65740 and r['sha256']==pins['auctions.raw'][1] and agg['receipt']==r,'receipt_binding')
 data=files['auctions.raw'];rows=data['data'];m=data['meta']
 need(0<len(rows)<=1000 and len(rows)==m['count']==m['total-count'] and m['total-pages']==1 and data['links']['next'] is None,'page')
 records={'13-Week':{},'26-Week':{}}
 for rr in rows:
  need(set(rr)==set(fields),'field_schema')
  need(rr['security_type']=='Bill' and rr['security_term'] in records and isinstance(rr['cusip'],str) and re.fullmatch('[0-9A-Z]{9}',rr['cusip']) is not None,'security_identity')
  issue,mat,auction,record=[date(rr[k]) for k in ('issue_date','maturity_date','auction_date','record_date')]
  need(dt.date(2017,1,1)<=issue<=dt.date(2019,12,31) and auction<issue<mat and record<=issue,'dates')
  s=rr['price_per100'];need(isinstance(s,str) and re.fullmatch(r'[0-9]{1,3}(?:\.[0-9]{1,6})?',s) is not None,'price_encoding')
  f=F(s);need(0<f<=100,'price_bounds')
  tab=records[rr['security_term']];need(issue not in tab,'unique_issue_term')
  tab[issue]=(mat,f)
 # Date selection before inspecting any economic fields.
 common=sorted(d for d in records['13-Week'].keys() & records['26-Week'].keys() if d.year==2017)
 need(bool(common),'start_available');start=common[0]
 sums={}
 for term,k in [('13-Week',8),('26-Week',4)]:
  day=start;flows=[];cash=1000000;principal=0;discounts=[];status='MAX_SCHEDULE_COMPLETED'
  for _ in range(k):
   rr=records[term].get(day)
   if rr is None:status='CANCELED_NO_EXACT_MATCH';break
   mat,price=rr
   need(day<mat<=dt.date(2019,12,31),'matured_within_scope')
   scaled=price*10000;q,rem=divmod(scaled.numerator,scaled.denominator)
   debit=q+int(2*rem>=scaled.denominator)
   need(cash>=debit,'funded')
   cash-=debit;flows.append(-debit)
   cash+=1000000;flows.append(1000000)
   discounts.append(1000000-debit);principal+=1000000;day=mat
  check(cash==1000000+sum(discounts)==1000000+sum(flows) and len(discounts)>0,'cash_oracle')
  gain=sum(discounts)
  z={'status':status,'legs':len(discounts),'scheduled_max_legs':k,'elapsed_days':(day-start).days,'terminal_cash_usd':money(cash),'gross_cash_gain_usd':money(gain),'principal_redeemed_usd':money(principal),'nominal_return_pct':str((Decimal(gain)/Decimal(10000)).quantize(Decimal('.0001'))),'net_cash_oracle':True,'all_positions_matured':True}
  for key,val in z.items():check(agg['results'][term][key]==val,'aggregate_field')
  sums[term]=z
 same=sums['13-Week']['elapsed_days']==sums['26-Week']['elapsed_days']
 check(agg['common_fully_matured_horizon']==same and agg['comparison']==('COMPARABLE_SAME_ELAPSED' if same else 'DISTINCT_ELAPSED_NO_RANK'),'elapsed')
 check(agg['status']=='PASS_SCOPED_HISTORICAL_CASH_CONTRACT' and agg['population_rows']==len(rows) and agg['common_2017_issue_dates']==len(common) and agg['initial_virtual_cash_usd']==agg['fixed_face_usd']=='10000.00' and agg['formal_qualification']=='NONE','scope')
 print(json.dumps({'status':'PASS' if not bad else 'HOLD','checks':n,'mismatches':sum(bad.values()),'categories':dict(bad),'population_rows':len(rows),'common_2017_issue_dates':len(common),'summary':sums,'common_fully_matured_horizon':same,'source_pins':{k:v[1] for k,v in pins.items()},'original_exit':'UNKNOWN_TRANSPORT_LOSS','source_gets':0},sort_keys=True))
try:main(Path(sys.argv[1]))
except BaseException as e:print(json.dumps({'status':'HOLD_INDEPENDENT','exception_type':type(e).__name__,'checks':n,'mismatches':sum(bad.values()),'categories':dict(bad)}));sys.exit(2)
