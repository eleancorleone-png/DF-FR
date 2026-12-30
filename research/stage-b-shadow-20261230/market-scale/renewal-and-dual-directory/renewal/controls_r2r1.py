import renewal_r2r1 as x,copy,json,types
n=0
def ck(v):
 global n
 assert v;n+=1
def bad(f):
 global n
 try:f()
 except (ValueError,KeyError,TypeError):n+=1;return
 raise AssertionError('missing refusal')
r=x.fixed();c=r.original();p,t,s,j,b,m=c.modules()
st={'ActiveState':'failed','SubState':'failed','Result':'exit-code','MainPID':'0','ExecMainStatus':'78','ExecMainStartTimestampMonotonic':'2000000','ExecMainExitTimestampMonotonic':'2000005','InvocationID':'1'*32,'ExecMainPID':'42'}
e={'_SYSTEMD_INVOCATION_ID':'1'*32,'_PID':'42','_BOOT_ID':'2'*32,'__MONOTONIC_TIMESTAMP':'2000003','__REALTIME_TIMESTAMP':'3000003','_TRANSPORT':'stdout','PRIORITY':'6','MESSAGE':'HOLD_METADATA_FULL_EPOCH_UNAVAILABLE'}
clocks=x.metadata_clock('2'*32,0,10**9,'2'*32,3*10**9,4*10**9,10**9)
ck(x.failed_meta_stop(st,[e],'2'*32,clocks))
for field,value in [('ActiveState','active'),('ExecMainStatus','75'),('MainPID','99'),('InvocationID','0'*32)]:
 bad(lambda:x.failed_meta_stop({**st,field:value},[e],'2'*32,clocks))
for field,value in [('_PID','7'),('_BOOT_ID','3'*32),('_SYSTEMD_INVOCATION_ID','3'*32),('__MONOTONIC_TIMESTAMP','2000006'),('MESSAGE','HOLD_SOURCE_OR_DURABILITY')]:
 bad(lambda:x.failed_meta_stop(st,[{**e,field:value}],'2'*32,clocks))
bad(lambda:x.failed_meta_stop(st,[e,e],'2'*32,clocks))
for field,value in [('_TRANSPORT','journal'),('PRIORITY','3'),('__REALTIME_TIMESTAMP','1999999'),('__REALTIME_TIMESTAMP','4000001')]:
 bad(lambda:x.failed_meta_stop(st,[{**e,field:value}],'2'*32,clocks))
bad(lambda:x.failed_meta_stop(st,[e,{**e,'MESSAGE':'HOLD_SOURCE_OR_DURABILITY'}],'2'*32,clocks))
bad(lambda:x.failed_meta_stop(st,[e,{**e,'_PID':'43','MESSAGE':'OTHER_FAILURE'}],'2'*32,clocks))
bad(lambda:x.failed_meta_stop(st,[e,{**e,'__MONOTONIC_TIMESTAMP':'2000006','MESSAGE':'HOLD_AFTER_EXIT'}],'2'*32,clocks))
bad(lambda:x.failed_meta_stop({**st,'ExecMainStartTimestampMonotonic':'999999'},[e],'2'*32,clocks))
bad(lambda:x.failed_meta_stop({**st,'ExecMainExitTimestampMonotonic':'3000001'},[e],'2'*32,clocks))
bad(lambda:x.metadata_clock('2'*32,4*10**9,0,'2'*32,3*10**9,4*10**9,10**9))
bad(lambda:x.metadata_clock('2'*32,0,5*10**9,'2'*32,3*10**9,4*10**9,10**9))
bad(lambda:x.metadata_clock('2'*32,0,10**9,'3'*32,3*10**9,4*10**9,10**9))
bad(lambda:x.metadata_clock('2'*32,2500000000,10**9,'2'*32,3*10**9,4*10**9,10**9))
bad(lambda:x.metadata_clock('2'*32,0,3500000000,'2'*32,3*10**9,4*10**9,10**9))
bad(lambda:x.metadata_clock('2'*32,2*10**9,10**9,'2'*32,3*10**9,4*10**9,10**9))

symbols=['SYNTH'+str(i)+'USDT' for i in range(30)]
rows=[{'symbol':q,'baseAsset':q[:-4],'quoteAsset':'USDT','status':'TRADING','isSpotTradingAllowed':True,'baseAssetPrecision':8,'quoteAssetPrecision':8,'filters':[{'filterType':'PRICE_FILTER','tickSize':'0.01'},{'filterType':'LOT_SIZE','stepSize':'0.1','minQty':'0.1','maxQty':'100'},{'filterType':'MIN_NOTIONAL','minNotional':'1'}]} for q in symbols]
old=x.strict_rows(c,s,p,{'symbols':rows},symbols);ck(len(old)==30)
for k,v in [('status','BREAK'),('isSpotTradingAllowed',False),('baseAsset','WRONG'),('quoteAsset','USD')]:
 z=copy.deepcopy(rows);z[0][k]=v;bad(lambda:x.strict_rows(c,s,p,{'symbols':z},symbols))
bad(lambda:x.strict_rows(c,s,p,{'symbols':rows[:-1]},symbols));bad(lambda:x.strict_rows(c,s,p,{'symbols':rows+[rows[0]]},symbols))
z=copy.deepcopy(rows);z[0]['filters'][0]['tickSize']='0.02';ck(x.strict_rows(c,s,p,{'symbols':z},symbols)!=old)
z=copy.deepcopy(rows);z.append({**rows[0],'symbol':'NEWSYNTHUSDT','baseAsset':'NEWSYNTH'});ck(x.strict_rows(c,s,p,{'symbols':z},symbols)==old)
print(json.dumps({'status':'PASS_RENEWAL_SYNTHETIC_CONTROLS_ONLY','checks':n,'directory_requests':0,'source_connections':0,'actual_auth_created':0,'real_orders':0},sort_keys=True))
