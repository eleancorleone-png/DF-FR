"""Synthetic-only exercise of actual R3 verifier parser/custody path.
No access to existing cohort-private, no network; artificial same-layout fixture root.
"""
import sys,os,json,hashlib,shutil,types,copy
from pathlib import Path
import source_verifier_r4r1 as v,dual
R=Path(__file__).resolve().parent;F=R/'source-verifier-artificial-r4r1';F.mkdir(mode=0o700)
src=v.SOURCE_DIR
# exact public candidate source only; not existing actual source records
for n in ['source_adapter_r4r1.py','clock_authority_r2.py']:shutil.copy2(src/n,F/n)
root=F/'cohort-private';root.mkdir(mode=0o700)
def raw(n,b):
 p=root/n;fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
 with os.fdopen(fd,'wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
 return v.h(b)
def obj(n,a):return raw(n,v.canon(a))
m=types.ModuleType('source_candidate_fixture');m.__file__=str(F/'source_adapter_r4r1.py');exec(compile((F/'source_adapter_r4r1.py').read_bytes(),m.__file__,'exec'),m.__dict__)
c=m.load(m.CLOCK_CODE,'artificial_clock')
boot=m.boot();epoch='ARTIFICIAL_TEST_EPOCH'
ident={'venue':'BINANCE','product':'SPOT','quote_asset':'USDT','settle_asset':'USDT','source_id':'BINANCE.SPOT.PUBLIC','base_asset':'SYNTHETIC','symbol':'SYNTHETICUSDT'}
q={'scope':'NEW_LANE03_DAILY_ARRIVAL_REFERENCE_ONLY','identity':ident,'boot_id':boot,'source_epoch':epoch,'first_live_open_ms':m.FIRST,'source_code_sha256':v.SOURCE_SHA,'clock_code_sha256':v.CLOCK_SHA}
qpin=obj('cohort-lock.private.json',q)
for stage in ('clock','history','live-first'):
 obj(stage+'-authorization.json',{'scope':'ONE_NEW_DAILY_SOURCE_STAGE_ONLY','stage':stage,'cohort_lock_sha256':qpin,'source_code_sha256':v.SOURCE_SHA})
 obj(stage+'-reservation.json',{'scope':stage,'max_requests':1})
sc=m.scope(ident,boot,epoch)
sent=(m.FIRST+120001,1000000000);rx=(m.FIRST+120002,1001000000);co=(m.FIRST+120003,1002000000)
traw=v.canon({'serverTime':m.FIRST+120000});crpin=raw('clock-source.private.bin',traw)
a=c.authority(q,traw,{},sent,rx,co,m.FIRST)
cr={'schema':'ONE_VENUE_TIME_HISTORY_BOUND_ONLY','cohort_lock_sha256':qpin,'source_epoch':epoch,'boot_id':boot,'request_url':c.BASE,'request_cache_control':'no-cache, no-store','http_status':200,'headers':{},'send':sent,'receive':rx,'commit':co,'raw_sha256':crpin}
crsha=obj('clock-receipt.private.json',cr);apin=obj('history-closure-authority.private.json',a)
obj('clock-final-witness.private.json',{'status':'FINAL_CLOCK_COMMIT','receipt_sha256':crsha,'authority_sha256':apin})
hr=[]
for i in range(60):
 t=m.START+i*m.DAY;hr.append([t,'10','12','9','11','10',t+m.DAY-1,'100',2,'1','11','0'])
hrraw=v.canon(hr);raw('history-source.private.bin',hrraw)
hrx=(m.FIRST+120006,1005000000);hco=(m.FIRST+120007,1006000000)
hist=m.make_history(sc,hrraw,m.parse_history(hr),hrx,hco)
hpin=obj('history.private.json',hist)
b=dict(**sc,clock_state=m.CLOCK,source_lock_sha256=qpin,history_batch_sha256=hpin)
bpin=obj('binding.private.json',b)
request={'schema':'ONE_HISTORY_REQUEST_PROOF','source_epoch':epoch,'boot_id':boot,'clock_authority_sha256':apin,'send_wall_ms':m.FIRST+120005,'send_mono_ns':1004000000,'received_wall_ms':hrx[0],'received_mono_ns':hrx[1],'commit_wall_ms':hco[0],'commit_mono_ns':hco[1]}
rpin=obj('history-request.private.json',request)
obj('history-final-witness.private.json',{'status':'FINAL_HISTORY_COMMIT','history_sha256':hpin,'binding_sha256':bpin,'request_sha256':rpin})
wire={'e':'kline','s':ident['symbol'],'E':m.LIVE_CLOSE,'k':{'s':ident['symbol'],'i':'1d','x':True,'t':m.FIRST,'T':m.LIVE_CLOSE-1,'o':'10','h':'12','l':'9','c':'11','v':'10','q':'100','V':'1','Q':'11'}}
lr=raw('live-first-source.private.bin',v.canon(wire))
live=m.make_live(sc,m.parse_live(wire,ident['symbol'],m.FIRST,60),hist,(m.LIVE_CLOSE,2000000000),(m.LIVE_CLOSE+1,2001000000))
auth={'closed_flag_verified':True,'source_event_private_sha256':lr,'connection_wall_ms':m.LIVE_CLOSE-60000,'connection_mono_ns':1990000000,'absolute_clock':m.CLOCK}
authpin=obj('live-first-authority.private.json',auth)
rr={'schema':m.SCHEMA,'binding':b,'history':hist,'live':[live]}
rsha=obj('receipt.private.json',rr)
obj('live-first-final-witness.private.json',{'status':'FINAL_LIVE_SOURCE_COMMIT','receipt_sha256':rsha,'authority_sha256':authpin})
# Only test-local module globals altered; live verifier default has both pins unset.
def reject(f,why):
 try:f()
 except ValueError as e:assert why in str(e),(why,str(e));return
 raise AssertionError(why)
reject(v.verify_actual_first,'NATIVE_APPROVAL_PINS_REQUIRED')
v.SOURCE_DIR=F;v.APPROVED_SOURCE_LOCK=qpin;v.APPROVED_CLOSURE_AUTHORITY=apin
r,p,b1=v.verify_actual_first();assert r==rr and p==rsha and b1==b
dual.validate_receipt(r,p,b1)
v.APPROVED_SOURCE_LOCK='0'*64;reject(v.verify_actual_first,'EXTERNAL_APPROVAL_BIND');v.APPROVED_SOURCE_LOCK=qpin
v.APPROVED_CLOSURE_AUTHORITY='0'*64;reject(v.verify_actual_first,'EXTERNAL_APPROVAL_BIND');v.APPROVED_CLOSURE_AUTHORITY=apin
obj('terminal-hold.json',{'status':'SYNTHETIC_TEST_HOLD'});reject(v.verify_actual_first,'TERMINAL_HOLD')
print(json.dumps({'status':'PASS_R4R1_LOCAL_READBACK_SYNTHETIC_LAYOUT_ONLY','checks':6,'historical_clock_checked_at_send_not_current':True,'actual_source_pins_default_none':True,'native_readback_parses_raw':True,'wrong_expected_lock_refused':True,'wrong_expected_clock_proof_refused':True,'terminal_hold_refused':True,'actual_market_requests':0,'real_orders':0},sort_keys=True))
