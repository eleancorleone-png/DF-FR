"""Pure original signal extraction; no historical I/O, no strategy ranking."""
def need(v,code):
    if not v:raise ValueError(code)
def signal(rows):
    """Rows chronological OHLC. Fixed TV reference, not claimed exact vendor parity."""
    p=None;a=None;up=None;low=None;direction=1;trs=[];closes=[];highs=[];lows=[];br=0;out=[]
    for o,h,l,c in rows:
        need(0<l<=min(o,c)<=max(o,c)<=h,"OHLC")
        tr=h-l if p is None else max(h-l,abs(h-p),abs(l-p))
        trs.append(tr)
        if len(trs)>=10:
            first=a is None
            a=sum(trs[-10:])/10 if first else (a*9+tr)/10
            bu=(h+l)/2+3*a;bl=(h+l)/2-3*a
            up=bu if first or bu<up or p>up else up
            low=bl if first or bl>low or p<low else low
            direction=1 if first else (-1 if c>up else 1) if direction==1 else (1 if c<low else -1)
            st=int(direction==-1)
        else:st=None
        # Prior completed 20 bars' high/low, strict crossing; no intrabar trigger.
        if len(highs)>=20:
            if c>max(highs[-20:]):br=1
            elif c<min(lows[-20:]):br=0
            breakout=br
        else:breakout=None
        closes.append(c);highs.append(h);lows.append(l)
        sma=int(c>sum(closes[-20:])/20) if len(closes)>=20 else None
        out.append((st,sma,breakout,1,0))
        p=c
    return out
