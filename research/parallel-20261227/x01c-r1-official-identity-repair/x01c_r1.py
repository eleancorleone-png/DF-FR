import argparse,bisect,csv,datetime as dt,hashlib,html.parser,io,json,math,os,pathlib,random,re,statistics,urllib.parse,urllib.request,urllib.error
D=dt.date
L,H=D(2012,1,1),D(2025,12,31)
EX=[(D.fromisoformat(a),D.fromisoformat(b)) for a,b in [('2013-10-01','2013-11-30'),('2018-12-24','2019-03-31'),('2023-01-31','2023-03-31'),('2025-10-01','2025-12-31')]]
FIELDS='report_date_as_yyyy_mm_dd,cftc_contract_market_code,market_and_exchange_names,contract_market_name,futonly_or_combined,open_interest_all,m_money_positions_long_all,m_money_positions_short_all'.split(',')
Q={'$select':','.join(FIELDS),'$where':"cftc_contract_market_code='067651' AND report_date_as_yyyy_mm_dd >= '2012-01-01T00:00:00' AND report_date_as_yyyy_mm_dd < '2026-01-01T00:00:00'",'$order':FIELDS[0]+' ASC','$limit':'1000'}
URLS={'cot':'https://publicreportinghub.cftc.gov/resource/72hh-3qpy.csv?'+urllib.parse.urlencode(Q),'inventory':'https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?f=W&n=PET&s=W_EPC0_SAX_YCUOK_MBBL'}
META='07a6fc2b48e46a1f3470e7f490ee7341c9b5fd1698f4410459641078a83d498f'
def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok,code):
    if not ok:raise ValueError(code)
def integer(s):
    s=s.strip()
    need(bool(re.fullmatch(r'(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)',s)),'INTEGER_SCHEMA')
    return int(s.replace(',',''))
def cot(b):
    r=csv.DictReader(io.StringIO(b.decode('utf-8-sig')))
    need(r.fieldnames==FIELDS,'COT_HEADER')
    out={}; n=0
    for row in r:
        n+=1
        need(None not in row and all(v is not None for v in row.values()),'COT_ROW')
        d=dt.datetime.fromisoformat(row[FIELDS[0]]).date()
        need(L<=d<=H and d not in out,'COT_DATE')
        need(row[FIELDS[1]].strip()=='067651' and row[FIELDS[2]].strip().upper() in ('CRUDE OIL, LIGHT SWEET - NEW YORK MERCANTILE EXCHANGE','WTI-PHYSICAL - NEW YORK MERCANTILE EXCHANGE') and row[FIELDS[3]].strip().upper()=='WTI-PHYSICAL' and row[FIELDS[4]].strip().upper()=='FUTONLY','COT_IDENTITY')
        oi,l,s=map(integer,[row[x] for x in FIELDS[5:]])
        need(oi>0 and l<=oi and s<=oi,'COT_POSITIONS')
        out[d]=(l-s)/oi
    need(0<n<1000 and list(out)==sorted(out),'COT_CAP_OR_ORDER')
    return out
class Tables(html.parser.HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True);self.tables=[];self.stack=[];self.row=None;self.cell=None;self.words=[]
    def handle_starttag(self,t,a):
        if t=='table':self.stack.append([])
        elif t=='tr' and self.stack:self.row=[]
        elif t in ('td','th') and self.row is not None:self.cell=[]
    def handle_data(self,s):
        self.words.append(s)
        if self.cell is not None:self.cell.append(s)
    def handle_endtag(self,t):
        if t in ('td','th') and self.cell is not None:
            self.row.append(' '.join(' '.join(self.cell).split()));self.cell=None
        elif t=='tr' and self.row is not None and self.stack:
            self.stack[-1].append(self.row);self.row=None
        elif t=='table' and self.stack:self.tables.append(self.stack.pop())
def inventory(b):
    p=Tables();p.feed(b.decode('utf-8'))
    heading=' '.join(' '.join(p.words).split()).lower()
    need('cushing' in heading and 'ending stocks' in heading and 'crude oil' in heading and 'thousand barrels' in heading and ('excluding spr' in heading or 'excl. spr' in heading or 'excl spr' in heading),'EIA_IDENTITY')
    matches=[t for t in p.tables if any(any(re.fullmatch(r'[0-9]{4}[- ](?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)',c,re.I) for c in row[:1]) for row in t)]
    need(len(matches)==1,'EIA_TABLE')
    t=matches[0];out={};mcount=0;ignored=0
    head=' '.join(' '.join(r) for r in t[:8]).lower()
    need('week 1' in head and 'week 5' in head and 'end date' in head and 'value' in head,'EIA_COLUMNS')
    for row in t:
        if not row:continue
        m=re.fullmatch(r'([0-9]{4})[- ](Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)',row[0],re.I)
        if not m:continue
        y=int(m[1]);mon=dt.datetime.strptime(m[2].title(),'%b').month
        need(len(row)==11,'EIA_ROW_WIDTH')
        mcount+=1
        if not 2012<=y<=2025:
            ignored+=1;continue
        for i in range(1,11,2):
            label,val=row[i:i+2]
            if not label:
                need(not val,'EIA_UNLABELED_VALUE');continue
            d=None
            for fmt in ('%m/%d/%Y','%m/%d/%y','%m/%d','%d','%b %d','%d-%b'):
                try:
                    q=dt.datetime.strptime(label,fmt).date()
                    d=q if '%Y' in fmt or '%y' in fmt else D(y,mon if fmt=='%d' else q.month,q.day)
                    break
                except ValueError:pass
            need(d is not None and d.year==y and d.month==mon and d.weekday()==4 and L<=d<=H and d not in out,'EIA_DATE')
            if val in ('','-','--','NA','N/A','W'):continue
            out[d]=integer(val)
    need(mcount>0 and out,'EIA_EMPTY')
    return out,ignored
def days(n):return dt.timedelta(days=n)
def panel(s,m):
    keys=sorted(m);rows=[];count={}
    f=L+days((4-L.weekday())%7)
    while f+days(7)<=H:
        target=f+days(7);a=f-days(35);b=f-days(28)
        reason=None
        j=bisect.bisect_right(keys,f-days(24))-1
        if a<L or (f.year<=2019)!=(target.year<=2019):reason='BOUNDARY'
        elif j<0 or (f-keys[j]).days>31:reason='COT_LAG'
        elif any(max(lo,min(a,keys[j]))<=min(hi,target) for lo,hi in EX):reason='EXCLUSION'
        elif not all(x in s for x in (f,target,a,b)):reason='STOCK_MISSING'
        if reason:count[reason]=count.get(reason,0)+1
        else:rows.append((f,s[target]-s[f],s[b]-s[a],m[keys[j]]))
        f+=days(7)
    return rows,count
def fit(rows,aug):
    y=[r[1] for r in rows]; xs=[[r[2] for r in rows]]
    if aug:xs.append([r[3] for r in rows])
    means=[statistics.mean(x) for x in xs]; ym=statistics.mean(y)
    centered=[[z-m for z in x] for x,m in zip(xs,means)]
    scales=[math.sqrt(math.fsum(z*z for z in x)) for x in centered]
    need(all(s>0 and math.isfinite(s) for s in scales),'OLS_ZERO_VARIANCE')
    u=[[z/s for z in x] for x,s in zip(centered,scales)]
    v=[math.fsum(a*(b-ym) for a,b in zip(x,y)) for x in u]
    if aug:
        corr=math.fsum(a*b for a,b in zip(*u));den=1-corr*corr
        need(den>1e-12,'OLS_RANK')
        beta=[(v[0]-corr*v[1])/den,(v[1]-corr*v[0])/den]
    else:beta=v
    beta=[x/s for x,s in zip(beta,scales)]
    need(all(math.isfinite(z) for z in beta+[ym]),'OLS_NONFINITE')
    return lambda r:ym+math.fsum(b*(x-m) for b,x,m in zip(beta,r[2:],means))
def aggregate(rows):
    tr=[r for r in rows if r[0].year<=2019];te=[r for r in rows if r[0].year>=2020]
    need(len(tr)>=3 and len(te)>=200,'COVERAGE')
    B,A=fit(tr,False),fit(tr,True);base=D(2020,1,3)
    blocks=[[] for _ in range(((D(2025,12,26)-base).days//91)+1)];stats={}
    for r in te:
        d,y,i,m=r
        errs=[abs(y-B(r)),abs(y-A(r)),abs(y),abs(y-i)]
        need(all(math.isfinite(z) for z in errs),'NONFINITE')
        blocks[(d-base).days//91].append(errs[0]-errs[1])
        stats.setdefault(d.year,[]).append(errs)
    def summary(a):
        return dict(n=len(a),mae=dict(zip(('baseline','augmented','zero','persistence'),[statistics.mean(x) for x in zip(*a)])))
    result=summary([x for a in stats.values() for x in a])
    need(sum(bool(b) for b in blocks)>=20 and result['mae']['baseline']>0,'BLOCK_OR_BMAE')
    rng=random.Random(20261228); draws=[]
    for _ in range(2000):
        chosen=[blocks[rng.randrange(len(blocks))] for j in blocks]
        flat=[x for b in chosen for x in b]
        if flat:draws.append(statistics.mean(flat))
    need(len(draws)>=1900,'BOOTSTRAP_EMPTY')
    draws.sort();lo,hi=(draws[int((len(draws)-1)*p)] for p in (.025,.975))
    delta=result['mae']['baseline']-result['mae']['augmented'];threshold=.05*result['mae']['baseline']
    result.update(train_n=len(tr),annual={str(k):summary(v) for k,v in sorted(stats.items())},block_counts=list(map(len,blocks)),draws=len(draws),delta=delta,relative=delta/result['mae']['baseline'],ci=[lo,hi],verdict='SUPPORTED_SCOPED' if delta>=threshold and lo>0 else 'NOT_SUPPORTED' if hi<=0 else 'NOT_SUPPORTED_MATERIAL_DESCRIPTIVE' if hi<threshold else 'UNRESOLVED')
    return result
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a,**kw):return None
def get(k,root,receipts):
    need(k=='inventory','R1_COT_GET_FORBIDDEN')
    url=URLS[k];rec={'source':k,'url':url,'started_utc':dt.datetime.now(dt.timezone.utc).isoformat()};receipts.append(rec)
    try:
        with urllib.request.build_opener(NoRedirect).open(urllib.request.Request(url,headers={'User-Agent':'DF-FR government research','Accept':'text/csv' if k=='cot' else 'text/html'}),timeout=30) as r:
            rec.update(status=r.status,content_type=r.headers.get('Content-Type'),response_url=r.geturl())
            need(r.status==200 and r.geturl()==url,'HTTPS_IDENTITY')
            need(('csv' if k=='cot' else 'html') in (rec['content_type'] or '').lower(),'CONTENT_TYPE')
            b=r.read(8388609)
            need(len(b)<=8388608,'BODY_CAP')
            with open(root/(k+'.raw'),'xb') as f:f.write(b);f.flush();os.fsync(f.fileno())
            rec.update(bytes=len(b),sha256=sha(b))
            return b
    except urllib.error.HTTPError as e:
        rec['status']=e.code;raise ValueError('HTTP_REJECTED') from None
    except (urllib.error.URLError,TimeoutError,OSError):
        raise ValueError('TRANSPORT_FAILURE') from None
    finally:rec['ended_utc']=dt.datetime.now(dt.timezone.utc).isoformat()
def toy():
    assert integer('1,234')==1234
    d=D(2012,1,6)
    h='<html>Weekly Cushing Ending Stocks excluding SPR of Crude Oil (Thousand Barrels)<table><tr><th>Year-Month</th><th>Week 1 End Date Value Week 5</th></tr><tr><td>2012-Jan</td>'+''.join('<td>'+str(i)+'</td><td>10</td>' for i in [6,13,20,27])+'<td></td><td></td></tr><tr><td>2026-Jan</td>'+''.join('<td>BAD</td><td>NOT NUMERIC</td>' for _ in range(5))+'</tr></table></html>'
    o,k=inventory(h.encode());assert len(o)==4 and k==1 and o[d]==10
    try:inventory(h.replace('2012-Jan','2012-Feb').encode());raise AssertionError
    except ValueError as e:assert str(e)=='EIA_DATE'
    r=[(d+days(i*7),2+3*i+4*(i%3),i,i%3) for i in range(20)]
    f=fit(r,True);assert max(abs(f(x)-x[1]) for x in r)<1e-10
    try:fit([(d,i,i,i) for i in range(5)],True);raise AssertionError
    except ValueError as e:assert str(e)=='OLS_RANK'
    c=','.join(FIELDS)+'\n2012-01-03T00:00:00.000,067651,"CRUDE OIL, LIGHT SWEET - NEW YORK MERCANTILE EXCHANGE",WTI-PHYSICAL,FutOnly,100,30,20\n'
    assert cot(c.encode())=={D(2012,1,3):.1}
    try:cot(c.replace('FutOnly','Combined').encode());raise AssertionError
    except ValueError as e:assert str(e)=='COT_IDENTITY'
    assert cot(c.replace('"CRUDE OIL, LIGHT SWEET - NEW YORK MERCANTILE EXCHANGE"','WTI-PHYSICAL - NEW YORK MERCANTILE EXCHANGE').encode())=={D(2012,1,3):.1}
    for wrong in (c.replace('067651','06765J'),c.replace('FutOnly','Futures Only'),c.replace('NEW YORK MERCANTILE EXCHANGE','ICE FUTURES EUROPE'),c.replace('CRUDE OIL, LIGHT SWEET','WTI FINANCIAL'),c.replace(',WTI-PHYSICAL,FutOnly',',UNKNOWN,FutOnly')):
        try:cot(wrong.encode());raise AssertionError
        except ValueError as e:assert str(e)=='COT_IDENTITY'
    return {'controls':13,'actual_get':0,'status':'PASS'}
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--toy',action='store_true');ap.add_argument('--execute',action='store_true');ap.add_argument('--root');ap.add_argument('--source-sha');a=ap.parse_args()
    if a.toy:
        assert not a.execute
        print(json.dumps(toy(),sort_keys=True));return
    need(a.execute and a.root and sha(pathlib.Path(__file__).read_bytes())==a.source_sha,'SOURCE_PIN')
    root=pathlib.Path(a.root);os.umask(0o077);root.mkdir(mode=0o700)
    receipts=[];result={'metadata_sha256':META,'source_sha256':a.source_sha,'historical_availability':'UNKNOWN','price_route':'HOLD_NOT_ACQUIRED'}
    try:
        import stat
        p=pathlib.Path('/home/northstarlab/df-fr-x01c-20261228-private/actual/cot.raw')
        need(p.is_file() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o600,'COT_PRIVATE_MODE')
        b=p.read_bytes();need(len(b)==102861 and sha(b)=='58489c13d40e5e14d10c9b198fa8f2bc5f7fb90afcded364b9082a9e48e01aa6','COT_PRIVATE_PIN')
        result['cot_reuse']={'bytes':len(b),'sha256':sha(b),'mode':'0600','get':0}
        m=cot(b);s,ignored=inventory(get('inventory',root,receipts));rows,drop=panel(s,m)
        result.update(cot_count=len(m),inventory_count=len(s),inventory_outside_months=ignored,excluded=drop)
        result.update(aggregate(rows))
    except (ValueError,UnicodeError,csv.Error) as e:
        # Do not emit raw input labels or parser messages.
        code=str(e)
        result.update(verdict='HOLD',reason=code if re.fullmatch('[A-Z0-9_]+',code) else 'PARSE_FAILURE')
    result['get_receipts']=receipts
    b=(json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
    with open(root/'aggregate.json','xb') as f:f.write(b);f.flush();os.fsync(f.fileno())
    print(b.decode(),end='')
if __name__=='__main__':main()
