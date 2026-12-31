"""Only symbol binding generalized from pinned Spot common Kline parser. No source IO."""
from decimal import Decimal,InvalidOperation

def validate(expected_symbol,wire,rx_wall,rx_mono,connected_wall,connected_mono,index,lock_wall):
 o=safe_json(wire)
 need(type(o) is dict and o.get('e')=='kline','EVENT_TYPE_OR_SCHEMA');need(o.get('s')==expected_symbol,'SYMBOL')
 k=o.get('k');need(type(k) is dict,'KLINE_SCHEMA');need(k.get('s')==expected_symbol,'SYMBOL');need(k.get('i')=='1m','INTERVAL');need(type(k.get('x')) is bool,'CLOSED_FLAG')
 start,end,event=k.get('t'),k.get('T'),o.get('E')
 need(all(type(t) is int for t in (start,end,event,rx_wall,rx_mono,connected_wall,connected_mono,lock_wall)),'TIMESTAMP_TYPE')
 need(start%60000==0 and end-start==59999,'MINUTE_ALIGNMENT_DURATION')
 need(start<=event,'SOURCE_EVENT_BEFORE_OPEN')
 need(rx_mono>connected_mono,'MONOTONIC_SEQUENCE')
 rx_ms=rx_wall//1000000;cn_ms=connected_wall//1000000;lk_ms=lock_wall//1000000
 # Previous strict raw cross-clock comparison is measured separately, never
 # granted as eligibility. No cross-domain offset or tolerance is applied.
 raw_strict=(event<=rx_ms)
 if not k['x']:return None,raw_strict
 need(event>=end,'SOURCE_CLOSED_EVENT_BEFORE_END')
 raw_strict=bool(raw_strict and start>lk_ms and end+1>cn_ms and rx_ms>=end+1 and rx_ms-(end+1)<=15000 and rx_ms>=cn_ms)
 val={}
 for q in ('o','h','l','c','v','q'):
  s=k.get(q);need(type(s) is str and 1<=len(s)<=64,'OHLCV_FIELD')
  try:d=Decimal(s)
  except (InvalidOperation,ValueError):raise ContractError('OHLCV_DECIMAL') from None
  need(d.is_finite() and d>=0,'OHLCV_DECIMAL');val[q]=d
 need(0<val['l']<=min(val['o'],val['c'])<=max(val['o'],val['c'])<=val['h'],'OHLCV_RELATION')
 return {'record_index':index,'received_wall_ns':rx_wall,'received_mono_ns':rx_mono,'connected_wall_ns':connected_wall,'connected_mono_ns':connected_mono,'event_ms':event,'open_ms':start,'close_inclusive_ms':end,'end_exclusive_ms':end+1,'payload':o,'wire_text':wire,'raw_cross_clock_strict_diagnostic_pass':raw_strict},raw_strict
