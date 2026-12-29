import json,sys
from decimal import localcontext,ROUND_HALF_EVEN
from pathlib import Path
import consumer_decimal as c
# All fabricated positive close marks; same ratio range. Exercise only six-event pure target, no market/network or original profiles.
s=None;rows=[]
for i in range(6):
 t=120000+i*60000
 rows.append({'session_id':'INDEPENDENT-EXTREME-CLOCK','record_index':i+1,'received_mono_ns':100+i,'open_ms':t,'event_ms':t+60000,'open':'1e-200','close':'2e-200'})
for x in rows[:5]:s=c.advance(s,x)['state']
a=c.advance(s,rows[5])
out={'default_accepted':True,'narrow_context_accepted':False,'narrow_context_targets_match':None,'market_requests':0}
try:
 with localcontext() as ctx:
  ctx.prec=10;ctx.Emin=0;ctx.Emax=10;ctx.rounding=ROUND_HALF_EVEN
  b=c.advance(s,rows[5]);out['narrow_context_accepted']=True
  out['narrow_context_targets_match']=a['receipt']['decision']==b['receipt']['decision']
except Exception: pass
print(json.dumps(out,sort_keys=True))

