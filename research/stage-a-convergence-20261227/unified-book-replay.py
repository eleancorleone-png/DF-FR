import json,zlib,binascii,hashlib
from decimal import Decimal as D
from pathlib import Path
from collections import Counter
import datetime as dt
P=Path('book-private.jsonl')
depth=100
symbols=('PF_XBTUSD','PF_ETHUSD')
state={s:{'bids':{},'asks':{}} for s in symbols}
oracle={s:{'bids':[],'asks':[]} for s in symbols}
counts={s:Counter() for s in symbols}
times={}
seen=set()
fail=[]
hashers={s:hashlib.sha256() for s in symbols}
first={}
first_data={}
def digits(x):return format(x,'f').replace('.','').lstrip('0')
def checks(book):
    return zlib.crc32(''.join(digits(p)+digits(q) for side in ('asks','bids') for p,q in sorted(book[side].items(),reverse=side=='bids')[:10]).encode()) & 0xffffffff
def different_digits(x):
    tup=x.as_tuple()
    a=''.join(map(str,tup.digits))
    if tup.exponent>0:a+='0'*tup.exponent
    return a.lstrip('0')
def independent_checksum(book):
    buf=bytearray()
    for side in ('asks','bids'):
        for p,q in book[side][:10]:
            buf.extend(different_digits(p).encode('ascii'))
            buf.extend(different_digits(q).encode('ascii'))
    return binascii.crc32(buf)&0xffffffff
def fail_at(kind,ordinal,s):
    if len(fail)<20:fail.append([kind,ordinal,s])
    counts[s]['failures']+=1
for expected,line in enumerate(P.open()):
    w=json.loads(line); ordinal=w['ordinal']; assert ordinal==expected
    root=json.loads(w['raw'],parse_float=D,parse_int=D)
    if root.get('channel')!='book':continue
    mode=root['type']
    for row in root['data']:
        s=row['symbol']; assert s in symbols
        counts[s][mode]+=1
        if mode=='snapshot':
            if s in seen:fail_at('unexpected_snapshot',ordinal,s)
            seen.add(s)
            state[s]={'bids':{},'asks':{}}
            oracle[s]={'bids':[],'asks':[]}
        elif s not in seen:fail_at('pre_snapshot',ordinal,s);continue
        if 'sequence' in row or 'seq' in row:counts[s]['sequence_field']+=1
        stamp=row.get('timestamp')
        if stamp:
            t=dt.datetime.fromisoformat(stamp)
            if s in times and t<times[s]:counts[s]['timestamp_regressions']+=1
            if s in times and t==times[s]:counts[s]['same_timestamp']+=1
            times[s]=t
        for side in ('asks','bids'):
            for x in row[side]:
                p,q=x['price'],x['qty']; assert p>0 and q>=0
                if q==0:state[s][side].pop(p,None); counts[s]['deletions']+=1
                else:state[s][side][p]=q
            # Separate sorted list implementation: sequential remove then insert and re-sort/truncate
            for x in row[side]:
                p,q=x['price'],x['qty']
                l=[pair for pair in oracle[s][side] if pair[0]!=p]
                if q>0:l.append((p,q))
                oracle[s][side]=l
            oracle[s][side]=sorted(oracle[s][side],key=lambda pair:pair[0],reverse=side=='bids')[:depth]
            state[s][side]=dict(sorted(state[s][side].items(),reverse=side=='bids')[:depth])
        if any(list(state[s][side].items())!=oracle[s][side] for side in ('bids','asks')):fail_at('independent_state',ordinal,s)
        else:counts[s]['state_matches']+=1
        c1=checks(state[s]); c2=independent_checksum(oracle[s])
        if c1!=c2:fail_at('independent_crc',ordinal,s)
        if 'checksum' not in row:fail_at('missing_crc',ordinal,s)
        elif c1!=int(row['checksum']):fail_at('server_crc',ordinal,s)
        else:counts[s]['server_crc_matches']+=1
        if state[s]['bids'] and state[s]['asks'] and max(state[s]['bids'])>=min(state[s]['asks']):fail_at('crossed',ordinal,s)
        if len(state[s]['bids'])<depth or len(state[s]['asks'])<depth:counts[s]['below_subscribed_depth']+=1
        if s not in first:
            first[s]={side:dict(state[s][side]) for side in ('asks','bids')}
        hashers[s].update(repr(oracle[s]).encode())
        first_data.setdefault(s,{"first_receive_ns":w['receive_ns']})["last_receive_ns"]=w['receive_ns']
negative={}
for s,b in first.items():
    c=checks(b)
    top=min(b['asks'])
    tail=max(b['asks'])
    m={side:dict(b[side]) for side in ('asks','bids')};m['asks'][top]+=D('1')
    n={side:dict(b[side]) for side in ('asks','bids')};n['asks'][tail]+=D('1')
    negative[s]={'top_ask_mutation_detected':checks(m)!=c,'depth_100_tail_mutation_invisible':checks(n)==c,'deep_state_diff':n!=b}
summary={'counts':{s:dict(c) for s,c in counts.items()},'first_last':first_data,'failures_first20':fail,'negative_controls':negative,'state_stream_hash':{s:h.hexdigest() for s,h in hashers.items()},'raw_sha256':hashlib.sha256(P.read_bytes()).hexdigest(),'scope':'Observed L2 depth100; CRC top10 only; no sequence field or historical full book or true order fills'}
print(json.dumps(summary,indent=2,sort_keys=True))
