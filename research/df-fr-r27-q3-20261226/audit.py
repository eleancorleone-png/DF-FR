import json,hashlib,pathlib,decimal,collections
p=pathlib.Path(__file__).parent
raw=(p/"private-prefix.json").read_bytes()
assert hashlib.sha256(raw).hexdigest()==json.loads((p/"prepare.json").read_text())["prefix_sha256"]
data=json.loads(raw)
n=json.loads((p/"result.json").read_text())
assert n["status"]=="PASS_SCOPED_PRIVATE_REAL_SAMPLE_CHECKPOINT_PARITY"
D=decimal.Decimal
states={};zeros=0;cross=0;mx=0;total=0;previous=None;checkpoints=0
for i,e in enumerate(data):
 header=e["header"];snapshot=header["event_type"]=="snapshot"
 if snapshot:
  assert i==0
  states.clear();previous=header["last_update_id"]
 else:
  a,b,c=(header[k] for k in ("first_update_id","final_update_id","prev_final_update_id"))
  assert a<=b and (c==previous or i==1 and a<=previous<=b)
  previous=b
 for side,px,sz in e["levels"]:
  total+=1;assert side in ("bid","ask")
  k=(side,D(px));q=D(sz)
  if q==0:
   zeros+=k not in states;states.pop(k,None)
  else:states[k]=q
 if i==0 or (i+1)%100==0 or i==len(data)-1:
  checkpoints+=1
  mx=max(mx,len(states))
  bids=[p for (s,p) in states if s=="bid"];asks=[p for (s,p) in states if s=="ask"]
  cross+=bool(bids and asks and max(bids)>=min(asks))
assert len(data)==n["groups"]==4855 and checkpoints==n["checkpoints"]==50 and total==n["source_rows"]==1000377 and zeros==n["unknown_level_deletes"] and cross==n["crossed_checkpoints"] and mx==n["max_visible_levels_at_checkpoints"]
assert n["real_orders"]==n["market_requests_in_replay"]==0 and n["strategy_eligible"] is False
print(json.dumps({"status":"PASS_INDEPENDENT_DECIMAL_PREFIX_SUMMARY","groups":len(data),"rows":total,"checkpoints":checkpoints,"max_visible_levels":mx,"unknown_delete_count":zeros,"crossed_groups":cross,"raw_exported":False},sort_keys=True))
