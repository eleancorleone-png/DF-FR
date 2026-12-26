"""All-day physical quality check. No raw price/order/trade values emitted."""
import h5py,numpy as np,datetime as dt,hashlib,pathlib,json,statistics,sys,re
from collections import Counter
SHA="3c418a55a492ebe2e39c8513cd7fc7e3e6827dc1a176af09fdcaad9f3485bae6"
p=pathlib.Path(sys.argv[1])
assert p.stat().st_size==152759953
with p.open("rb") as f:assert hashlib.file_digest(f,"sha256").hexdigest()==SHA
rows_by_day=[];storage_by_day=[];regress=Counter();day_flags=Counter();month=Counter();schema=set()
with h5py.File(p,"r") as f:
    assert len(f)==250
    dates=[]
    for d in sorted(f):
        assert re.fullmatch("d2017[0-9]{4}",d)
        date=dt.datetime.strptime(d[1:],"%Y%m%d").date()
        assert isinstance(f.get(d,getlink=True),h5py.HardLink)
        g=f[d];assert isinstance(g,h5py.Group) and list(g)==["table"] and isinstance(g.get("table",getlink=True),h5py.HardLink)
        x=g["table"];assert isinstance(x,h5py.Dataset) and x.ndim==1 and not x.external and not x.is_virtual and not x.dtype.hasobject
        schema.add(str(x.dtype)); n=int(x.shape[0]);assert n>0
        rows_by_day.append(n);storage_by_day.append(int(x.id.get_storage_size()))
        dates.append(date)
        month[date.strftime("%Y-%m")]+=1
        prev={};daily=Counter()
        for start in range(0,n,65536):
            r=x[start:min(start+65536,n)]
            for key in ["index","time"]:
                a=r[key];assert a.dtype.kind in "iu"
                daily[key+"_regress"]+=int(np.sum(a[1:]<a[:-1]))+int(key in prev and a[0]<prev[key])
                daily[key+"_equal"]+=int(np.sum(a[1:]==a[:-1]))+int(key in prev and a[0]==prev[key])
                prev[key]=a[-1]
            daily["rows"]+=len(r)
        assert daily["rows"]==n
        regress.update(daily)
        for k in ["index_regress","time_regress","index_equal","time_equal"]:
            day_flags[k]+=int(daily[k]>0)
    assert len(schema)==1 and len(set(dates))==250
    assert regress["rows"]==sum(rows_by_day)==9869579
result={"status":"SCOPED_ALL_ROWS_PHYSICAL_PROFILE","source":{"name":"WSELOB-2017 PEKAO","doi":"10.17632/3g4mhdp899.1","license":"CC BY 4.0","author":"Adam Marszałek","sha256":SHA,"bytes":p.stat().st_size},"row_checks":dict(regress),"days_with_observations":dict(day_flags),"date_count":len(dates),"first_date":str(dates[0]),"last_date":str(dates[-1]),"weekend_dates":sum(d.weekday()>=5 for d in dates),"months":dict(month),"rows_per_day":{"min":min(rows_by_day),"median":statistics.median(rows_by_day),"max":max(rows_by_day)},"dataset_storage_bytes":sum(storage_by_day),"raw_rows_exported":0,"time_unit_semantics":"UNKNOWN","market_session_completeness":"UNKNOWN","order_book_replay":"NOT_RUN"}
print(json.dumps(result,indent=2,sort_keys=True))
