import csv, datetime, hashlib, json, math, pathlib, sys, statistics
p=pathlib.Path(sys.argv[1]); q=pathlib.Path(sys.argv[2])
e=json.loads(q.read_text())
assert hashlib.sha256(p.read_bytes()).hexdigest()==e['input_sha256']
# Reconstruct just the fixed common endpoint grid using an independent CSV parser.
data={}
with p.open(encoding='utf-8-sig',newline='') as f:
    for row in csv.DictReader(f):
        assert (row['FREQ'],row['CURRENCY_DENOM'],row['EXR_TYPE'],row['EXR_SUFFIX'])==('D','EUR','SP00','A')
        d=datetime.date.fromisoformat(row['TIME_PERIOD'])
        c=row['CURRENCY']; assert c in ('GBP','JPY','USD') and c not in data.setdefault(d,{})
        v=float(row['OBS_VALUE']); assert math.isfinite(v) and v>0
        data[d][c]=v
assert len(data)==1537 and all(set(v)=={'GBP','JPY','USD'} for v in data.values())
dates=sorted(data); rows=[]
for a,b in zip(dates,dates[1:]):
    # log ratio, rather than difference of logs
    x,y,z=(math.log(data[b][c]/data[a][c]) for c in ('GBP','JPY','USD'))
    rows.append((b.year,(b-a).days,a.year!=b.year,x,y,z))
checks=0; max_error=0.0
def audit(r,g):
    global checks,max_error
    assert len(r)==g['n'] and sum(t[1]==1 for t in r)==g['one_day_intervals'] and sum(t[2] for t in r)==g['cross_year_intervals']
    x,y,z=zip(*(t[3:] for t in r)); u=tuple(a-b for a,b in zip(x,z));v=tuple(a-b for a,b in zip(y,z))
    a=statistics.correlation(x,y); b=statistics.correlation(u,v); delta=b-a
    assert (abs(delta)>=.2)==g['abs_delta_ge_0_20']
    pairs=[(a,g['corr_eur']),(b,g['corr_usd']),(delta,g['delta_usd_minus_eur'])]
    for k,t,w in [('cov_xy',x,y),('cov_xz',x,z),('cov_yz',y,z),('var_z',z,z),('cov_usd_actual',u,v)]:
        pairs.append((statistics.covariance(t,w),g['covariance_terms'][k]))
    pairs.extend([(g['covariance_terms']['cov_usd_actual']-g['covariance_terms']['cov_usd_identity'],g['covariance_terms']['residual'])])
    for got,want in pairs:
        err=abs(got-want);assert err<=1e-12;max_error=max(max_error,err);checks+=1
    assert g['max_row_identity_error']<=1e-12;checks+=5
for k,g in e['by_ending_year'].items():audit([t for t in rows if t[0]==int(k)],g)
for key,gs in e['periods'].items():
    lo,hi=map(int,key.split('-'));r=[t for t in rows if lo<=t[0]<=hi]
    audit(r,gs['all']);audit([t for t in r if t[1]==1],gs['one_day'])
assert len(rows)==e['common_intervals'] and sum(t[2] for t in rows)==e['cross_year_intervals_total']
print(json.dumps({'status':'PASS_SCOPED_INDEPENDENT_AGGREGATE','groups':10,'checks':checks,'max_abs_error':max_error,'input_sha256':e['input_sha256'],'result_sha256':hashlib.sha256(q.read_bytes()).hexdigest(),'method':'independent CSV, log ratios, statistics covariance/correlation; no raw output','raw_rows_public':0,'qualification':False},sort_keys=True,indent=2))
