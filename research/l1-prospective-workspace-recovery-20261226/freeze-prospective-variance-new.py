"""Pre-target scientific observation, no order routing or recommendations."""
import datetime as dt,hashlib,json,math,os
from pathlib import Path
P=Path(__file__).resolve().parent
src=P/"ohlc.json"; raw=src.read_bytes()
pin="670bec41db0cb586294ca4e166c1681d1fc40089c5bb8a8ec09b8a205b830aee"
assert hashlib.sha256(raw).hexdigest()==pin
target=dt.datetime(2026,12,27,tzinfo=dt.timezone.utc)
day=int(target.timestamp())//86400
now=dt.datetime.now(dt.timezone.utc)
assert now<target, "never create a retrospective forecast"
rows=json.loads(raw)["result"]["XXBTZUSD"][:-1];assert len(rows)==720
groups={}
for x in rows:
    if x[0]//86400<=day-2:groups.setdefault(x[0]//86400,[]).append(x)
daily={}
for date,g in sorted(groups.items()):
    if len(g)!=24:continue
    assert [x[0] for x in g]==[date*86400+3600*k for k in range(24)]
    daily[date]=math.fsum(math.log(float(x[4])/float(x[1]))**2 for x in g)
assert sorted(daily)==list(range(min(daily),day-1))
week=[daily[x] for x in range(day-8,day-1)]
v=dict(schema="L1-PROSPECTIVE-VARIANCE-1",target_start_utc=target.isoformat(),target_end_utc=(target+dt.timedelta(days=1)).isoformat(),frozen_at_utc=now.isoformat(),source_sha256=pin,forecast_rule="sum hourly log(close/open)^2 per complete UTC day; exclude immediately prior UTC day",candidate_week_mean=math.fsum(week)/7,baseline_available_mean=math.fsum(daily.values())/len(daily),source_days=len(daily),last_permitted_day_utc=dt.datetime.fromtimestamp((day-2)*86400,tz=dt.timezone.utc).date().isoformat(),score="QLIKE(candidate,realized) and squared error vs expanding available mean; single observation no statistical claim",real_orders=0)
out=P/"prospective-variance-20261227-private.json"
payload=json.dumps(v,sort_keys=True,separators=(",",":")).encode()
fd=os.open(out,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
with os.fdopen(fd,"wb") as f:f.write(payload);f.flush();os.fsync(f.fileno())
print(json.dumps(dict(status="FROZEN_BEFORE_TARGET",target_start_utc=v["target_start_utc"],target_end_utc=v["target_end_utc"],frozen_at_utc=v["frozen_at_utc"],last_permitted_day_utc=v["last_permitted_day_utc"],source_days=len(daily),private_forecast_sha256=hashlib.sha256(payload).hexdigest(),code_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),raw_rows_public=0,real_orders=0,scope="New independently frozen pre-target variance observation after original private loss; identical rule, forecasts private; no observed outcome yet."),indent=2,sort_keys=True))


