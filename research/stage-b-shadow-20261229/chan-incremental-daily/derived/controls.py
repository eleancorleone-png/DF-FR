import consume as D,json,copy
N=0
def ck(x):
 global N;assert x;N+=1
def fail(fn,msg):
 try:fn()
 except ValueError as e:ck(str(e)==msg)
 else:raise AssertionError(msg)
b={'source_id':'SYNTHETIC','symbol':'ZZTESTUSDT','timeframe_seconds':86400,'warmup_start_open_ms':D.src.OPEN-60*D.C.DAY,'warmup_end_exclusive_ms':D.src.OPEN,'observation_session_start_mono_ns':1}
st=D.C.core.fresh(b);cs=D.I.fresh()
def e(i,phase='EXPOSED_PREHEAT',rx=None):
 a=b['warmup_start_open_ms']+i*D.C.DAY;c=100+i
 return {'source_id':b['source_id'],'symbol':b['symbol'],'timeframe_seconds':86400,'open_ms':a,'end_exclusive_ms':a+D.C.DAY,'closed':True,'ohlc':list(map(str,[c,c+2,c-1,c+1])),'phase':phase,'received_mono_ns':rx}
for i in range(60):
 x=e(i);st,_=D.C.core.advance(st,x);cs,_=D.I.step(cs,list(map(float,x['ohlc'])))
chan={'scope':'EXPOSED_PREHEAT_ONLY','observation_count':0,'state':cs,'source_binding':b,'last_open_ms':D.src.OPEN-D.C.DAY,'candidate_ids':['SYNTH_A','SYNTH_B']}
initial=D.C.initial(st,'BOOT',100,'ARRIVAL_REFERENCE_OBSERVATION');row=e(60,'ARRIVAL_REFERENCE_OBSERVATION',110)
new,n=D.C.step(initial,row,'BOOT',110,100)
record={'new':new,'reference_account_intervals':n,'received_mono_ns':110,'real_orders':0,'virtual_fills':False};commit={'index':1,'post_fsync_mono_ns':120}
def go(a=chan,i=initial,r=record,c=commit,x=row,boot='BOOT',wall=D.START,now=130,prior=False):return D.derive(a,i,r,c,x,boot,wall,now,prior)
z=go();ck(z['state']['count']==61 and z['observation_count']==1 and len(z['targets'])==2)
ck(z['decision_mono_ns']>z['source_commit_mono_ns']);ck(z['reference_intervals']==0 and not z['economic_scoring'])
fail(lambda:go(prior=True),'DUPLICATE_DERIVED_OBSERVATION')
fail(lambda:go(wall=D.START-1),'DERIVATION_WINDOW_EXPIRED')
fail(lambda:go(wall=D.STOP),'DERIVATION_WINDOW_EXPIRED')
fail(lambda:go(boot='OTHER'),'BOOT_CHANGED_HOLD')
fail(lambda:go(now=120),'DERIVED_RECEIPT_ORDER')
fail(lambda:go(a={**chan,'observation_count':1}),'CHAN_PREHEAT')
fail(lambda:go(x={**row,'symbol':'WRONG'}),'SOURCE_MISMATCH')
fail(lambda:go(x={**row,'open_ms':row['open_ms']+D.C.DAY}),'EXPECTED_CONTIGUOUS_DAY')
fail(lambda:go(r={**record,'reference_account_intervals':12}),'FIRST_TARGET_ONLY')
y=copy.deepcopy(record);y['new']['decision']['CASH']='1';fail(lambda:go(r=y),'ORIGINAL_STATE_AND_RAW_PARITY')
out={'status':'PASS_SYNTHETIC_DERIVED_FIRST_TARGET_CONTROLS','checks':N,'actual_market_rows':0,'new_get':0,'economic_scoring':False,'real_orders':0}
with open('controls-technical.json','x') as f:json.dump(out,f,sort_keys=True)
print(json.dumps(out,sort_keys=True))
