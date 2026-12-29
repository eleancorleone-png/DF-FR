from pathlib import Path
import hashlib
B=Path('/home/northstarlab/df-fr-usdm-arrival-synthetic-20261229-private')
s=(B/'usdm-live.py').read_text()
assert hashlib.sha256((B/'usdm-live.py').read_bytes()).hexdigest()=='ad8974198104a27176ff86a5aef5395d36dbd0d8451f40db7320e263d3f95f44'
add="""# R1 source-order repair (synthetic proofs only; live NOT_RUN)
Original prelock irrevocably held unexecuted; no source connection occurred.
An initial source label establishes the anchor; strictly earlier labels refuse SOURCE_ORDER. Same-label partial updates may evolve (identity/open fixed and source event nondecreasing); same-label closed repeats must match the entire canonical nested kline; a partial update following anchor closure is invalid. The first later label must be contiguous, and an anchor label cannot resume after later labels are observed. Validate every frame via pinned parser before invoking the anchor. Close/volume/high/low evolving partial updates are not treated as duplicate closed facts; no economics from anchor. A third-party permission and Owner/main-control go-ahead are unchanged. No widened networking, request cap, source, or eligibility.
"""
p=B/'SOURCE-PLAN-R1.md';p.write_text(add,encoding='utf-8')
h=hashlib.sha256(p.read_bytes()).hexdigest()
s=s.replace("REST='https://fapi.binance.com/fapi/v1/exchangeInfo'",f"PINS[BASE/'SOURCE-PLAN-R1.md']='{h}'\nREST='https://fapi.binance.com/fapi/v1/exchangeInfo'")
anchor="""class Anchor:
 # Tracks only first source-label context; never feeds anchor values to consumer.
 def __init__(self):
  self.first=None;self.last_event=None;self.k=None;self.later=False;self.latest_label=None
 def accept(self,raw):
  k=raw['k'];t=k['t'];e=raw['E']
  if self.first is None:
   self.first=t;self.k=k;self.last_event=e;self.latest_label=t
   return False
  need(t>=self.first and t>=self.latest_label,'SOURCE_ORDER')
  if t==self.first:
   need(not self.later,'SOURCE_ORDER')
   need(all(k.get(x)==self.k.get(x) for x in ('s','i','t','T')) and Decimal(k['o'])==Decimal(self.k['o']),'ANCHOR_IDENTITY_CONFLICT')
   need(e>=self.last_event,'SOURCE_EVENT_ORDER')
   if self.k['x']:
    need(k['x'] and k==self.k,'ANCHOR_CLOSED_CONFLICT')
   elif e==self.last_event:
    need(k==self.k,'ANCHOR_SAME_EVENT_CONFLICT')
   self.k=k;self.last_event=e
   return False
  if not self.later:need(t==self.first+60000,'SOURCE_GAP')
  self.later=True;self.latest_label=t
  return True
"""
assert "def alarm(*_):" in s
s=s.replace("def alarm(*_):",anchor+"def alarm(*_):")
s=s.replace("ws=None;first=None;last=None","ws=None;anchor=Anchor();last=None")
old="""    if first is None:first=topic
    # Strict source epoch: first partial/closed bar establishes source-label anchor only.
    if topic<=first:
     out['initial_label_skips']+=1;continue
"""
assert old in s
s=s.replace(old,"""    if not anchor.accept(raw):
     out['initial_label_skips']+=1;continue
""")
s=s.replace("topic!=first+60000","topic!=anchor.first+60000")
(B/'usdm-live-r1.py').write_text(s,encoding='utf-8')
print(hashlib.sha256((B/'usdm-live-r1.py').read_bytes()).hexdigest(),h)

