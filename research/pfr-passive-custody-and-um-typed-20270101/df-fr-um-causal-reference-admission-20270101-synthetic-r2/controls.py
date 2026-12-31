import json,hashlib,copy,dataclasses
import admission as A
U,S=A.existing();n=0
def ck(x):
 global n
 assert x;n+=1
def reject(f):
 try:f()
 except (ValueError,TypeError,KeyError):ck(True)
 else:raise AssertionError('EXPECTED_HOLD')
def row(sym='FIXBUSDT',base='FIXB',cm=False):
 r={'symbol':sym,'pair':sym,'baseAsset':base,'quoteAsset':'USDT','marginAsset':'USDT','contractType':'PERPETUAL','underlyingType':'COIN','status':'TRADING','onboardDate':60000,'deliveryDate':9999999999999,'pricePrecision':8,'quantityPrecision':8,'maintMarginPercent':'0.0001','requiredMarginPercent':'0.0001','filters':[{'filterType':'PRICE_FILTER','minPrice':'0.1','maxPrice':'10000','tickSize':'0.1'},{'filterType':'LOT_SIZE','minQty':'0.01','maxQty':'100','stepSize':'0.01'},{'filterType':'MARKET_LOT_SIZE','minQty':'0.02','maxQty':'50','stepSize':'0.02'},{'filterType':'MIN_NOTIONAL','notional':'5'}]}
 if cm:r.pop('status');r.update(contractStatus='HALT',contractSize=100,marginAsset=base,quoteAsset='USD')
 return r
def pair(row_,cm=None):
 ur=json.dumps({'symbols':[row_]},sort_keys=True).encode();vr=json.dumps({'symbols':[cm or row('CMONLYUSD','CMONLY',True)]},sort_keys=True).encode()
 x=U.Stamp('UM',U.UM_GET,'clock','boot',1,2,10,11,200,True,'SYNTHETIC_CONTRACT_ONLY',hashlib.sha256(ur).hexdigest())
 y=U.Stamp('CM',U.CM_GET,'clock','boot',3,4,12,13,200,True,'SYNTHETIC_CONTRACT_ONLY',hashlib.sha256(vr).hexdigest())
 return U.bind_pair(S,ur,x,vr,y)
cut=100_200_000_000;wall=cut;boot='boot';clock='clock';symbol='FIXBUSDT';p=pair(row())
def contract(p_=p,cut_=cut):return A.product_from_pair(U,S,p_,symbol,cut_mono=cut_,cut_wall=cut_,boot=boot,clock=clock)
c=contract();ck(c['price_filter'][2]=='1/10' and c['lot_filter'][2]=='1/100' and c['market_lot_filter'][2]=='1/50' and c['min_notional']=='5')
ck('maintenance' not in c and c['quantity_unit']=='SIGNED_BASE')
for field,val in [('status','HALT'),('contractType','CURRENT_QUARTER'),('marginAsset','BTC'),('onboardDate',None),('deliveryDate',True),('pair','DIFFERENT')]:
 r=row();r[field]=val;reject(lambda:contract(pair(r)))
r=row();r['filters']=[x for x in r['filters'] if x['filterType']!='MARKET_LOT_SIZE'];reject(lambda:contract(pair(r)))
r=row();r['filters'].append(copy.deepcopy(r['filters'][0]));reject(lambda:contract(pair(r)))
reject(lambda:contract(pair(row(),row('FIXBUSDT','FIXB',True))))
reject(lambda:contract(cut_=601_000_000_000))
reject(lambda:contract(dataclasses.replace(p,um_raw=p.um_raw+b' ')))
active={role:{'boot':boot,'clock':clock,'invocation':'INV'+role,'segment':'SEG'+role} for role in A.ROLE}
def make(role,event,rx,wit,wire,cont=True):
 a=active[role];return A.fact(c,role,boot=boot,clock=clock,invocation=a['invocation'],segment=a['segment'],event_ms=event,received_ns=rx,witness_ns=wit,wire=wire,continuous=cont)
def km(op,rx):
 event=op+60100;return make('KLINE',event,rx,rx+100_000_000,{'e':'kline','E':event,'s':symbol,'k':{'s':symbol,'i':'1m','x':True,'t':op,'T':op+59999,'o':'100','h':'102','l':'99','c':'101'}})
def mm(event,rx,t):return make('MARK',event,rx,rx+100_000_000,{'e':'markPriceUpdate','E':event,'s':symbol,'p':'100.1','i':'99.9','r':'0.002','T':t,'st':1})
def hh(t,rx):return make('HISTORY',t,rx,rx+100_000_000,{'symbol':symbol,'fundingTime':t,'fundingRate':'0.001','markPrice':'103','rateType':'Regular'})
k=km(60000,100_000_000_000);m=mm(120000,99_000_000_000,180000);hist=hh(180000,160_000_000_000)
policy={'scope':A.SCOPE,'contract_id':c['contract_id'],'basis':'HYPOTHETICAL_PREDECLARED_NOT_MEASURED','fee_rate':'1/1000','initial_margin_ratio':'1/3','max_leverage':'3','maintenance_tiers':[{'floor':'0','cap':'1000','rate':'1/100','cum':'0'},{'floor':'1000','cap':'5000','rate':'1/50','cum':'10'}]}
args=dict(U=U,S=S,pair=p,symbol=symbol,cut_mono=cut,cut_wall=wall,boot=boot,clock=clock,k=k,marks=[m],active=active,policy=policy,max_notional='2000')
d=A.decision_admission(**args);ck(d['status']=='SYNTHETIC_TYPED_INPUT_ONLY' and d['actual_admission'].startswith('HOLD'))
ck(d['book_input']['mark']['indicative_rate']=='1/500' and 'funding_input' not in d and d['model_assumptions']['actual_fee'].startswith('UNKNOWN'))
# Future mark payload must not be touched, even if malformed.
future=dataclasses.replace(m,witness_ns=cut+1,wire={'broken':True})
ck(A.prior_mark(c,k,[m,future],active,cut)['mark']==d['book_input']['mark'])
for bad in [dataclasses.replace(m,continuous=False),dataclasses.replace(m,boot='OTHER'),dataclasses.replace(m,contract_id='FOREIGN'),dataclasses.replace(m,witness_ns=k.received_ns),dataclasses.replace(m,received_ns=80_000_000_000,witness_ns=80_100_000_000),dataclasses.replace(m,wire={**m.wire,'p':'99'})]:
 reject(lambda:A.prior_mark(c,k,[bad],active,cut))
reject(lambda:A.prior_mark(c,k,[mm(120200,99_000_000_000,180000)],active,cut))
reject(lambda:A.prior_mark(c,k,[mm(30000,99_000_000_000,180000)],active,cut))
reject(lambda:A.history(hh(30000,160_000_000_000),c,active['HISTORY'],161_000_000_000))
reject(lambda:A.prior_mark(c,k,[mm(110000,97_000_000_000,180000),m],active,cut))
reject(lambda:A.prior_mark(c,k,[m,mm(120000,99_200_000_000,180000)],active,cut))
bad=copy.deepcopy(policy);bad['scope']='ACTUAL';reject(lambda:A.hypothetical_assumptions(c,bad,'2000'))
bad=copy.deepcopy(policy);bad['maintenance_tiers'][1]['floor']='1001';reject(lambda:A.hypothetical_assumptions(c,bad,'2000'))
bad=copy.deepcopy(policy);bad['maintenance_tiers'][1]['cum']='9';reject(lambda:A.hypothetical_assumptions(c,bad,'2000'))
reject(lambda:A.hypothetical_assumptions(c,policy,'5001'))
bad=copy.deepcopy(policy);bad['initial_margin_ratio']='1/4';reject(lambda:A.hypothetical_assumptions(c,bad,'2000'))
pos={'scope':A.SCOPE,'contract_id':c['contract_id'],'quantity_unit':'SIGNED_BASE','position_authority':'SYNTHETIC_DURABLE_OUTSTANDING_MODEL_POSITION_NOT_ORDER_ADMISSION','continuous':True,'quantity':'-2','venue_from_ms':150000,'venue_through_ms':200000,'known_at_ns':120_000_000_000,'timing_rule':'SYNTHETIC_CONTINUOUS_POSITION_EVENT_LABELS'}
pos['position_id']=A.dig(pos)
cv={'scope':A.SCOPE,'contract_id':c['contract_id'],'boot':boot,'mark_segment':m.segment,'history_segment':hist.segment,'boundary_ms':180000,'complete_boundaries':[180000],'continuous':True,'position_id':pos['position_id']}
settle=lambda p_=pos,h_=hist,c_=cv:A.settle_regular(d,args,pending=m,realized=h_,position=p_,coverage=c_,active=active,cut=161_000_000_000)
z=settle();ck(z['funding_input']['final_rate']=='1/1000' and z['funding_input']['associated_mark']=='103' and z['funding_input']['signed_quantity']=='-2')
ck(z['funding_input']['actual_funding_payment'].startswith('UNKNOWN'))
reject(lambda:settle(h_=m))
reject(lambda:settle(h_=dataclasses.replace(hist,witness_ns=162_000_000_000)))
reject(lambda:settle(h_=hh(180001,160_000_000_000)))
reject(lambda:settle(c_={**cv,'continuous':False}))
reject(lambda:settle(c_={**cv,'complete_boundaries':[]}))
for key,val in [('venue_from_ms',165000),('venue_through_ms',195000),('known_at_ns',160_000_000_000),('timing_rule','ACTUAL_ACCOUNT')]:
 bad={**pos,key:val};bad['position_id']=A.dig({k:v for k,v in bad.items() if k!='position_id'});reject(lambda:settle(p_=bad,c_={**cv,'position_id':bad['position_id']}))
for rate_type in ('Special',None):
 h=copy.deepcopy(hist.wire);h['rateType']=rate_type;bad=dataclasses.replace(hist,wire=h,wire_digest=A.dig(h));reject(lambda:settle(h_=bad))
forged=copy.deepcopy(d);forged['book_input']['mark']['mark']='101';forged['decision_id']=A.dig({x:y for x,y in forged.items() if x!='decision_id'})
reject(lambda:A.settle_regular(forged,args,pending=m,realized=hist,position=pos,coverage=cv,active=active,cut=161_000_000_000))
reject(lambda:A.settle_regular(d,args,pending=mm(120000,99_000_000_000,180001),realized=hist,position=pos,coverage=cv,active=active,cut=161_000_000_000))
# No boundary cannot be established from missing history alone. Continuous
# mark facts with unchanged witnessed schedule and exact endpoint proof.
m2=mm(120000,99_000_000_000,300000);args2={**args,'marks':[m2]};d2=A.decision_admission(**args2)
seq=[m2]+[mm(120000+i*3000,100_000_000_000+i*2_500_000_000,300000) for i in range(1,21)]
end=km(120000,151_000_000_000);cv2={'scope':A.SCOPE,'contract_id':c['contract_id'],'boot':boot,'mark_segment':m2.segment,'start_event_ms':120000,'end_event_ms':180000,'complete_boundaries':[],'continuous':True}
nb=lambda marks=seq,cov=cv2:A.settle_no_boundary(d2,args2,end_k=end,marks=marks,coverage=cov,active=active,cut=152_000_000_000)
ck(nb()['funding_input']['kind']=='NO_BOUNDARY_IN_WITNESSED_SYNTHETIC_WINDOW')
reject(lambda:nb([m2,seq[-1]]));reject(lambda:nb(cov={**cv2,'continuous':False}))
# R1 independent counterexample: local witness fresh but missing final minute
# after last mark event label. Preserve rejection even with same coverage claim.
later_end=km(180000,151_000_000_000)
reject(lambda:A.settle_no_boundary(d2,args2,end_k=later_end,marks=seq,coverage=cv2,active=active,cut=152_000_000_000))
# Exact outstanding fractional model position not aligned to today's market
# lot is still valid funding evidence; separate new-order diagnostic HOLD.
odd={**pos,'quantity':'-0.013'};odd['position_id']=A.dig({k:v for k,v in odd.items() if k!='position_id'})
ck(settle(p_=odd,c_={**cv,'position_id':odd['position_id']})['funding_input']['signed_quantity']=='-13/1000')
reject(lambda:A.hypothetical_order_delta(c,old_quantity='-0.013',new_quantity='0',reference_price='100',order_type='MARKET_MODEL_ONLY'))
ck(A.hypothetical_order_delta(c,old_quantity='-0.013',new_quantity='0.087',reference_price='100',order_type='MARKET_MODEL_ONLY')['status']=='HYPOTHETICAL_FILTER_DIAGNOSTIC_ONLY')
reject(lambda:A.hypothetical_order_delta(c,old_quantity='0',new_quantity='0.02',reference_price='100',order_type='MARKET_MODEL_ONLY'))
reject(lambda:A.hypothetical_order_delta(c,old_quantity='0',new_quantity='0.1',reference_price='100.03',order_type='LIMIT_MODEL_ONLY'))
bad={**pos,'quantity_unit':'CONTRACTS'};bad['position_id']=A.dig({k:v for k,v in bad.items() if k!='position_id'});reject(lambda:settle(p_=bad,c_={**cv,'position_id':bad['position_id']}))
reject(lambda:settle(p_={**pos,'quantity':'4'}))

changed=copy.deepcopy(seq);changed[10]=mm(150000,125_000_000_000,250000);reject(lambda:nb(changed))
print(json.dumps({'status':'PASS_SYNTHETIC_UM_CAUSAL_TYPED_ADMISSION_ONLY','checks':n,'actual_reads':0,'actual_requests':0,'account_endpoints':0,'economic_values_output':0,'actual_deployments':0,'real_orders':0,'formal_qualification':'NOT_EVALUATED'},sort_keys=True))
