"""Small source-adapter controls, no market values or source requests."""
import json,copy,sys
from pathlib import Path
import observer as O
import lane02 as A
m=O.load();source=m.source_module();checks=0
def yes(v):
 global checks
 assert v
 checks+=1
def reject(fn,text):
 try:fn()
 except ValueError as e:yes(text in str(e))
 else:raise AssertionError('not rejected:'+text)
yes(source.LANE==A.LANE and source.SERVICE==A.SERVICE and source.UNIT==A.UNIT)
yes(source.source_unheld.__defaults__==(A.LANE,))
yes(source.guard.__defaults__[-2:]==(source.service_witness,source.source_unheld))
yes(source.service_witness.__globals__['LANE']==A.LANE and source.service_witness.__globals__['UNIT_PIN']==A.UNIT_PIN)
reject(lambda:A.retarget(source),'FRESH_COMMON_VERIFIER')
ids=['%064x'%i for i in range(1,13)]
i={'venue':'BINANCE','product':'SPOT','symbol':'SYNTHETIC2USDT','base_asset':'SYNTHETIC2','quote_asset':'USDT','settle_asset':'USDT','contract_family':'NONE','source_id':'BINANCE.SPOT.PUBLIC','asset_key':None}
b={'scope':'ARRIVAL_REFERENCE_LOCAL_SOURCE_ONLY','identity':i,'market_id':A.identity_id(i),'source':'wss://data-stream.binance.vision:443/ws/synthetic2usdt@kline_1m','interval_seconds':60,'status_freshness':'SNAPSHOT_ONLY_NOT_CONTEMPORANEOUS','fees':['0','1/400'],'formal_qualification':'NOT_EVALUATED','actual_service_consumption':'NOT_CONNECTED','candidate_ids':ids}
p={'private_config':b,'code_sha256':A.SOURCE_PIN}
a={'status':'OWNER_AUTHORIZED_ONE_NEW_SPOT_REFERENCE_SOURCE_ONLY','lane':'lane-02','service_code_sha256':A.SOURCE_PIN}
other={**i,'symbol':'SYNTHETIC3USDT','base_asset':'SYNTHETIC3'}
yes(A.validate_source_contract(b,p,a,other,ids)==b)
reject(lambda:A.validate_source_contract(b,p,a,i,ids),'DISTINCT_MARKET_DOMAIN')
reject(lambda:A.validate_source_contract(b,p,{**a,'lane':'lane-03'},other,ids),'SOURCE_AUTH')
reject(lambda:A.validate_source_contract(b,p,a,other,list(reversed(ids))),'SOURCE_BASELINE')
for field,value,msg in [('interval_seconds',300,'SOURCE_SCOPE'),('status_freshness','EXACT_METADATA_LOCAL_MONOTONIC_ONLY','SOURCE_SCOPE'),('fees',['0'],'SOURCE_SCOPE'),('source','synthetic','SOURCE_DOMAIN')]:
 bad={**b,field:value}
 reject(lambda:A.validate_source_contract(bad,{**p,'private_config':bad},a,other,ids),msg)
k={'x':True,'i':'1m','s':i['symbol'],'t':120000,'T':179999,'o':'10','h':'12','l':'9','c':'11','v':'5'}
wire={'k':k,'E':180000};env={'wire_text':json.dumps(wire),'payload':wire,'received_mono_ns':100}
receipt={'record_index':1,'real_orders':0,'virtual_fills':False,'decision_eligible':False}
row=[1,120000,180000,1,1,1,100,json.dumps(k),json.dumps(env),json.dumps(receipt),200]
r=source.check_row(row,b,1,1,1)
yes(r['event']['high']=='12' and r['event']['low']=='9' and r['event']['base_qty']=='5' and r['event']['source']==b['source'])
reject(lambda:source.check_row(row,b,1,2,1),'SOURCE_WITNESS')
bad=copy.deepcopy(row);bad[-1]=100;reject(lambda:source.check_row(bad,b,1,1,1),'SOURCE_WITNESS')
bad=copy.deepcopy(row);bad[2]=179998;reject(lambda:source.check_row(bad,b,1,1,1),'SOURCE_ROW')
yes(m.MAX_REFERENCE_BARS==240 and m.MAX_POPULATION==16 and m.MAX_FRESH==191 and m.MAX_OBSERVATION_SECONDS==12060)
yes(not (O.R/'authorization.json').exists())
# Read-only binding verifies exact actual metadata locally, never return identity.
actual=source.source_binding();yes(actual['interval_seconds']==60 and actual['status_freshness']=='SNAPSHOT_ONLY_NOT_CONTEMPORANEOUS')
epoch=source.service_witness();source.guard(epoch,__import__('time').monotonic_ns()+10**9);yes(True)
out={'status':'PASS_LANE02_ADAPTER_STATIC_AND_LOCAL_BINDING','checks':checks,'source_value_reads':0,'new_ws':0,'new_get':0,'economic_values_output':0,'raw_market_values_output':0,'actual_fills':0,'formal_qualification':'NOT_EVALUATED','observer_activation':'DISABLED'}
with (O.R/'technical.json').open('x') as f:json.dump(out,f,sort_keys=True)
print(json.dumps(out,sort_keys=True))
