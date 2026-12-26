import pathlib,json,hashlib,sys
from fractions import Fraction as F
P=pathlib.Path(__file__).parent
panel=json.loads((P/"panel.json").read_text());f=json.loads((P/"freeze.json").read_text());r=json.loads((P/"result.json").read_text())
assert hashlib.sha256((P/"panel.json").read_bytes()).hexdigest()==f["panel_sha"]=="462b9e40a923725cddf65094c1a6b61dd841dd1574bc908370bcd869d0e9b414"
assert r["status"]=="PASS_SCOPED" and r["real_orders"]==0 and r["formal_activation"] is False
rows_checked=order_count=fill_count=zero_count=partial_count=0
for c,a in zip(panel["cases"],r["arms"]):
 raw=(P/(a["arm"]+".json")).read_bytes();assert hashlib.sha256(raw).hexdigest()==a["sha256"]
 x=json.loads(raw);act=x["rows"];orders={o["t"]:o for o in act["orders"]};fills={}
 for z in act["fills"]:fills.setdefault(z["id"],[]).append(z)
 cash=F(5000);pos=F(0);used={};observed_at_intent={}
 for i,(bar,d,observed) in enumerate(zip(panel["rows"],panel["depths"],act["rows"])):
  close=F(bar[6]);t=bar[2];sig=None if i<5 else (close>F(panel["rows"][i-1][6]) if c["arm"]=="positive" else close<F(panel["rows"][i-1][6]) if c["arm"]=="counter" else False)
  assert observed["t"]==t and observed["signal"]==("WARMUP" if sig is None else "LONG" if sig else "FLAT") and F(observed["cash_before"])==cash and F(observed["base_before"])==pos
  assert act["reveals"][i]==[t,sig]
  submit=sig is not None and ((sig and pos==0) or (not sig and pos>0))
  if not submit:
   assert observed["action"]=="NONE" and t not in orders;rows_checked+=1;continue
  side="BUY" if sig else "SELL"
  qty=(cash*F(1,10)/close*1000).__floor__()*F(1,1000) if sig else pos
  price=close+(F(".05") if sig else -F(".05"))
  if qty<=0 or qty*price<10 or (sig and qty*price*F("1.001")>cash):
   assert observed["action"]=="NONE" and t not in orders;rows_checked+=1;continue
  key=(side,price);display=F(d)
  if key in observed_at_intent and observed_at_intent[key]!=display:used[key]=F(0)
  observed_at_intent[key]=display
  q=min(qty,display-used.get(key,F(0)));used[key]=used.get(key,F(0))+q
  o=orders[t];assert o["side"]==side and F(o["requested"])==qty and F(o["filled"])==q and F(o["leaves"])==qty-q
  assert F(o["limit_price"])==price and o["status"]==("FILLED" if q==qty else "CANCELED")
  ff=fills.get(o["id"],[]);assert len(ff)==(1 if q else 0)
  fee=q*price*F(".001")
  if q:
   z=ff[0];assert F(z["qty"])==q and F(z["price"])==price and F(z["commission"].split()[0])==fee
  cash+=(-q*price-fee) if sig else (q*price-fee);pos+=q if sig else -q
  assert cash>=0 and pos>=0
  rows_checked+=1;order_count+=1;fill_count+=q>0;zero_count+=q==0;partial_count+=0<q<qty
 assert cash==F(act["cash"]) and pos==F(act["base"]) and act["open_orders"]==0
orig=json.loads(pathlib.Path(sys.argv[1]).read_bytes())
assert orig["status"]=="HOLD";assert orig["actual"]==json.loads((P/"positive.json").read_bytes())["rows"]
assert rows_checked==360 and order_count==118 and fill_count==51 and zero_count==67 and partial_count==29
print(json.dumps({"status":"PASS_SEPARATE_FRACTION_MULTI_EVENT_AUDIT","rows":rows_checked,"virtual_orders":order_count,"positive_fills":fill_count,"zero_fills":zero_count,"partial_fills":partial_count,"i2a_original_positive_native_payload_exact_equal":True,"active_esa":0,"real_orders":0},sort_keys=True))
