#!/usr/bin/env python3
"""Read-only independent arithmetic for archived paired source-unit returns."""
import csv, hashlib, io, json, pathlib, re, sys, zipfile
from fractions import Fraction as F
ROOT=pathlib.Path(sys.argv[1])
PINS={
'T':('6_Portfolios_ME_DP_2x3_CSV.zip',71797,'1dbd8bc8cc4b88f3b29c9693f6c91f27eef597f32664caa807250147d4db04e7','"123cafdc4bcbdb1:0"'),
'X':('6_Portfolios_ME_DP_2x3_Wout_Div_CSV.zip',71749,'5a0e12d4201c0fd771c6cbc3fa769ea559ffcd04fc421aeff329235ea564bc0e','"14c2f6dc4bcbdb1:0"')}
GROUPS=('small lodp','me1 dp2','small hidp','big lodp','me2 dp2','big hidp')
def digest(x): return hashlib.sha256(x).hexdigest()
def ordinal(q):
    y,m=divmod(int(q),100)
    assert 1<=m<=12
    return y*12+m-1
def label(q):
    y,m=divmod(q,12)
    return y*100+m+1
A,B,C=map(ordinal,(196407,199407,202407))
R=range(A,C)
receipt_bytes=(ROOT/'source.json').read_bytes()
receipt=json.loads(receipt_bytes)
summary_bytes=(ROOT/'paired-summary.json').read_bytes()
main=json.loads(summary_bytes)
meta={}
loaded={}
for role,(filename,nbytes,hashstr,etag) in PINS.items():
    raw=(ROOT/filename).read_bytes()
    expected=receipt[role]
    assert (len(raw),digest(raw))==(nbytes,hashstr)
    assert (expected['file'],expected['bytes'],expected['sha256'],expected['etag'],expected['http'])==(filename,nbytes,hashstr,etag,200)
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        members=archive.namelist()
        assert len(members)==1 and members[0].casefold()==(filename[:-8]+'.csv').casefold()
        assert archive.getinfo(members[0]).file_size<=2000000 and archive.testzip() is None
        rows=list(csv.reader(io.StringIO(archive.read(members[0]).decode('ascii'))))
    titles=[i for i,row in enumerate(rows) if len(row)==1 and row[0].strip()=='Value Weight Average Returns -- Monthly']
    assert len(titles)==1
    at=titles[0]
    pre=' '.join(v for row in rows[:at] for v in row)
    assert '202412' in pre
    assert tuple(' '.join(x.lower().split()) for x in rows[at+1])==('',)+GROUPS
    values={}
    labels=[]
    for row in rows[at+2:]:
        if not row or not any(v.strip() for v in row): break
        assert len(row)==7 and re.fullmatch(r'\s*[0-9]{6}\s*',row[0])
        t=ordinal(row[0])
        labels.append(t)
        if A<=t<C:
            vals=[]
            for field in row[1:]:
                # Use exact hundredths, no percentage or return conversion.
                s=field.strip()
                assert re.fullmatch(r'[+-]?\d+(?:\.\d{1,2})?',s)
                x=F(s)
                assert x not in (F('-99.99'),F(-999))
                tick=x*100
                assert tick.denominator==1
                vals.append(tick.numerator)
            assert t not in values
            values[t]=tuple(vals)
    assert labels==list(range(ordinal(192707),ordinal(202412)+1))
    assert list(values)==list(R)
    meta[role]={'sha256':hashstr,'bytes':nbytes,'full_months':len(labels),'scope_months':len(values),'numeric_cells':len(values)*6,'unit_explicit_percent':bool(re.search(r'percent|% returns',pre,re.I))}
    loaded[role]=values
assert set(loaded['T'])==set(loaded['X'])
counts={'months':0,'mean':0,'sign_count':0,'decomposition':0,'telescoping':0}
errors=[]
max_error=F(0)
out={}
for w,(a,b) in {'P1':(A,B),'P2':(B,C)}.items():
    assert b-a==360 and main[w]['months']==b-a
    counts['months']+=1
    scope={}
    for size,offset in [('small',0),('big',3)]:
        metrics={}
        for name,start,end in [('H-L',0,2),('M-L',0,1),('H-M',1,2)]:
            # Use differences of integer sums, not main paired Decimal algorithm.
            ta=loaded['T']; xa=loaded['X']
            st=sum(ta[q][offset+end] for q in range(a,b))-sum(ta[q][offset+start] for q in range(a,b))
            sx=sum(xa[q][offset+end] for q in range(a,b))-sum(xa[q][offset+start] for q in range(a,b))
            # Separate independent per-month residual accumulation.
            sc=sum((ta[q][offset+end]-xa[q][offset+end])-(ta[q][offset+start]-xa[q][offset+start]) for q in range(a,b))
            assert st-sx==sc
            counts['decomposition']+=1
            ans=[F(v,100*(b-a)) for v in (st,sx,sc)]
            ref=main[w]['same_size'][size][name]
            keys=['mean_total_source_units','mean_ex_div_source_units','mean_distrib_related_source_units']
            for v,k in zip(ans,keys):
                err=abs(v-F(ref[k]))
                max_error=max(max_error,err)
                if err>F(1,10**48): errors.append((w,size,name,k))
                counts['mean']+=1
            signs=[sum(fn(ta[q][offset+end],ta[q][offset+start]) for q in range(a,b)) for fn in (lambda x,y:x>y,lambda x,y:x<y)]
            for n,k in zip(signs,['positive_total_months','negative_total_months']):
                if n!=ref[k]:errors.append((w,size,name,k))
                counts['sign_count']+=1
            metrics[name]={'means_exact_rational':[str(v) for v in ans],'positive_total_months':signs[0],'negative_total_months':signs[1],'zero_total_months':b-a-sum(signs)}
        for i in range(3):
            assert F(metrics['M-L']['means_exact_rational'][i])+F(metrics['H-M']['means_exact_rational'][i])==F(metrics['H-L']['means_exact_rational'][i])
            counts['telescoping']+=1
        scope[size]=metrics
    out[w]={'months':b-a,'scope':scope}
result={'status':'PASS_EXACT_COUNTS_TOLERANCE' if not errors else 'FAIL','source_receipt_sha256':digest(receipt_bytes),'paired_summary_sha256':digest(summary_bytes),'sources':meta,'checks':counts,'max_mean_error_float':float(max_error),'errors':errors,'aggregate':out,'unit':'original source units; exact hundredths are arithmetic scaling only, no percent conversion','limits':'exposed 202412 paired author monthly group averages; residual distribution-related arithmetic, not actual dividend cash, tradable NAV or independent evidence'}
with (ROOT/'independent-cold-receipt.json').open('x') as f:
    json.dump(result,f,indent=2);f.write('\n')
print(json.dumps({k:v for k,v in result.items() if k!='aggregate'}))
assert not errors
