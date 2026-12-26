"""Isolated nonmarketable IOC control using existing native runner and its fixed actual input."""
import hashlib,json
from pathlib import Path
p=Path(__file__).resolve().parent.parent/'stage-a-convergence-20261226'/'native-kraken-current-book.py'
raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()=='d48f83adfbe822271c6de5dd62859a519bec43f126f02fbb57267cb5da69d066'
code=raw.decode()
# Two narrowly scoped substitutions, leave native engine, accounting oracle and input pins unchanged.
a='worst=top[-1][0]'
b='o=e.cache.order(st.oid);exp,rem=direct(top,q);expfull,remfull=direct(full,q)'
assert code.count(a)==code.count(b)==1
code=code.replace(a,'worst=b["bids"][0][0]-tick if s>0 else b["asks"][0][0]+tick')
code=code.replace(b,'o=e.cache.order(st.oid);exp,rem=[],F(q);expfull,remfull=[],F(q)')
ns={'__file__':str(p),'__name__':'native_zero_control'}
exec(compile(code,str(p),'exec'),ns)
books=ns['load']()
r=ns['case']('PF_XBTUSD',books['PF_XBTUSD'],1,1000)
assert r['native_status']=='CANCELED' and r['native_fills']==0 and r['native_filled_fraction']==0
assert r['native_wallet_check'] and r['native_position_check'] and r['native_fee_cent_round_exact']
print(json.dumps({'status':'ACTUAL_NATIVE_VIRTUAL_NONMARKETABLE_IOC_ZERO_FILL','taker_fee_scenario':'no fill, no fee','wallet_position_exact':True,'native_status':'CANCELED','actual_virtual_orders':1,'virtual_fills':0,'cost_metric':'NOT_APPLICABLE','real_orders':0},sort_keys=True))
