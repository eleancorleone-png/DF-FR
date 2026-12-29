import importlib.util,sys,json,hashlib,copy
from pathlib import Path
from fractions import Fraction as Q
R=Path(__file__).parent
sys.dont_write_bytecode=True
sp=importlib.util.spec_from_file_location('binding',R/'field-binding.py')
m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
n=0
def ck(x):
 global n
 assert x
 n+=1
p=m.envelope(dict(e='markPriceUpdate',E=10,s='SYNTHUSDT',p='1000',i='700',r='0.004',T=100,st=1),m.MARK,10,11,12,'ONE')
h=m.envelope(dict(symbol='SYNTHUSDT',fundingTime=100,fundingRate='-0.002',markPrice='1200',rateType='Regular'),m.HISTORY,100,105,106,'TWO')
pos=dict(confirmed='FIXED_ARTIFICIAL_POSITION_FACT_NO_FILL',product=m.PRODUCT,quantity_base='-0.1',position_event_time=1,position_available_at=2)
coverage=dict(scope=m.SCOPE,mark_segment='ONE',history_segment='TWO',boundary=100,continuous=True)
def calc(p_=p,h_=h,c=coverage,t=110):return m.reference(p_,h_,pos,t,c)
a=calc()
ck(Q(a['value'])==-Q(pos['quantity_base'])*Q('1200')*Q('-.002'))
ck(a['associated_mark']=='1200' and a['prior_index_only']=='700')
ck(calc()==a and a['scope']=='REFERENCE_ONLY_NO_POSTINGS')
def alter(e,**k):
 x=copy.deepcopy(e);x['wire'].update(k);x['wire_sha']=m.sha(x['wire']);return x
for call in [lambda:calc(t=105),lambda:calc(p_=alter(p,st=2)),lambda:calc(h_=alter(h,markPrice=None)),lambda:calc(h_=alter(h,symbol='OTHER')),lambda:calc(h_=dict(h,source_gap=True)),lambda:calc(c=dict(coverage,continuous=False)),lambda:calc(p_=alter(p,T=101)),lambda:calc(h_=p)]:
 try:call()
 except m.ContractError:ck(True)
 else:ck(False)
out=dict(status='PASS_SYNTHETIC_REFERENCE_ONLY',checks=n,market_requests=0,ledger_postings=0,actual_clock_comparability='NOT_ESTABLISHED',coverage='CALLER_SYNTHETIC_ASSERTION',formal_qualification='NOT_EVALUATED')
(R/'independent-binding-receipt.json').write_text(json.dumps(out,sort_keys=True)+'\n')
print(json.dumps(out,sort_keys=True))
