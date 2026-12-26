import json,hashlib,datetime as dt,calendar,re,zlib
from pathlib import Path
from collections import Counter
from decimal import Decimal as D
from nautilus_trader.model import OrderBook,BookType,InstrumentId,BookOrder,OrderSide,Price,Quantity,OrderBookDelta,BookAction,RecordFlag
P=Path('book-private.jsonl')
assert hashlib.sha256(P.read_bytes()).hexdigest()=="cc3affc41c6fdb956ba3d842af8103ab5368f7028a32836af34bf151206cd960"
symbols={"PF_XBTUSD":"BTC-OBS.KRSIM","PF_ETHUSD":"ETH-OBS.KRSIM"}
ids={s:InstrumentId.from_str(v) for s,v in symbols.items()}
native={s:OrderBook(i,BookType.L2_MBP) for s,i in ids.items()}
ref={s:{"bids":{},"asks":{}} for s in ids}
counts={s:Counter() for s in ids}; hs={s:hashlib.sha256() for s in ids}
seen=set()
def parse_ts(t):
    v=re.fullmatch(r'(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)(?:\.(\d{1,9}))?Z',t)
    if not v:raise ValueError('unsupported source timestamp')
    return calendar.timegm(dt.datetime.fromisoformat(v[1]).timetuple())*10**9+int((v[2] or '').ljust(9,'0'))
def bo(side,p,q):
    return BookOrder(OrderSide.BUY if side=='bids' else OrderSide.SELL,Price.from_decimal(p),Quantity.from_decimal(q),0)
def dig(x):return format(x,'f').replace('.','').lstrip('0')
def crc(ref):
    return zlib.crc32(''.join(dig(p)+dig(q) for side in ('asks','bids') for p,q in sorted(ref[side].items(),reverse=side=='bids')[:10]).encode())&0xffffffff
def check_native(s):
    b=native[s]
    v={'bids':b.bids_to_dict(),'asks':b.asks_to_dict()}
    assert all(v[side]==ref[s][side] for side in ('bids','asks'))
    b.check_integrity()
    hs[s].update(repr(tuple(tuple(sorted(v[k].items())) for k in ('bids','asks'))).encode())
for number,line in enumerate(P.open()):
    w=json.loads(line);assert w['ordinal']==number
    j=json.loads(w['raw'],parse_float=D,parse_int=D)
    if j.get('channel')!='book':continue
    for row in j['data']:
        s=row['symbol']; b=native[s]; mode=j['type']; i=ids[s]
        ev=parse_ts(row['timestamp']); receive=w['receive_ns']; assert ev>0 and receive>0
        # Local receipt ordinal, not an exchange sequence identifier.
        seq=number+1; deltas=[]; flags=0
        if mode=='snapshot':
            assert s not in seen; seen.add(s)
            b.clear(seq,ev);counts[s]['native_clears']+=1
        else:assert s in seen
        for side in ('bids','asks'):
            r=ref[s][side]
            for x in row[side]:
                p,q=x['price'],x['qty']
                if q==0 and p not in r:
                    counts[s]['absent_zero_noops']+=1;continue
                action=BookAction.DELETE if q==0 else BookAction.UPDATE
                # Native MBP price-level update, type not venue order identity.
                deltas.append((action,bo(side,p,q)))
                if q:r[p]=q
                else:r.pop(p)
            # Exchange documents implicit depth truncation: explicit derived native adapter deletes.
            for p in sorted(r,reverse=side=='bids')[100:]:
                deltas.append((BookAction.DELETE,bo(side,p,D(0))))
                del r[p];counts[s]['derived_depth_truncations']+=1
        for k,(act,order) in enumerate(deltas):
            f=RecordFlag.F_LAST.value if k==len(deltas)-1 else 0
            b.apply_delta(OrderBookDelta(i,act,order,f,seq,ev,receive))
            counts[s]['native_deltas']+=1
        assert crc(ref[s])==row['checksum']
        check_native(s);counts[s]['native_full_depth_exact']+=1;counts[s][mode]+=1
assert all(c['native_full_depth_exact']>0 for c in counts.values())
print(json.dumps({'scope':'Native L2_MBP local reconstructed book, not venue sequence, queue or fills; no strategy or order submission. Native update/clear/delete applied to actual stream; depth truncation derived from documented contract; full display equality only against local independent exact Decimal state.','counts':{s:dict(c) for s,c in counts.items()},'stream_hash':{s:v.hexdigest() for s,v in hs.items()},'real_orders':0,'virtual_orders':0},sort_keys=True,indent=2))
