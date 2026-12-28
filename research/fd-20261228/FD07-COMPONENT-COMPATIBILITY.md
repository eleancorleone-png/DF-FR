# FD07 scoped component preflight
2026-12-28. Budget zero. FD02–04 fixed files read; FD05/06 fixed archives not established (FD05 expected path returned 404 in preceding turn); do not claim inheritance complete.
OpenBB V5 release openbb-v5.0.0 short commit 5a7517a, core 2.0.1 PyPI Python >=3.10,<4 Apache-2.0; V4 AGPL, breaking provider changes. Sources https://github.com/openbq-org/OpenBB/releases https://pypi.org/project/openbb-core/ https://docs.openbb.co/odp/python/migration-from-v4 . Core README on develop describes Fetcher, Pydantic, OBBject and entry points; not fixed source audit. Provider data rights separate. Frankfurter MIT code candidate per FD04; no new fixed source audit. DuckDB 1.4.3 selected trial pin, license and source not independently verified this round.
Actual container: requests 2.32.5 Apache-2.0 installed; DuckDB/OpenBB absent. pip download --no-deps --retries 0 --timeout 5 -d /tmp/fd07 duckdb==1.4.3 openbb-core==2.0.1 failed no matching distribution; separate openbb-core attempt same. No wheel, install or native test. Not evidence upstream incompatible.
Actual isolated requests fixture test:
```python
import requests
from requests.adapters import HTTPAdapter
from requests import Response
class Fixture(HTTPAdapter):
 def send(self,request,**kwargs):
  r=Response();r.status_code=200;r._content=b'{"base":"USD","rates":{"EUR":0.9},"date":"2020-01-02"}';return r
s=requests.Session();s.mount('https://',Fixture());r=s.get('https://fixture.invalid',timeout=1);assert r.json()['rates']['EUR']==.9
```
PASS one assertion, no network, not Frankfurter native test.
Actual SQLite 3.46.1 isolated tempfile test:
```python
import sqlite3,tempfile,pathlib
with tempfile.TemporaryDirectory() as d:
 p=pathlib.Path(d)/'sidecar.db'; c=sqlite3.connect(p);c.execute('create table obs(id text, observed text, available text, value real, primary key(id,observed,available))');c.executemany('insert into obs values(?,?,?,?)',[('FX','2020-01-01','2020-01-02',.9),('FX','2020-01-01','2020-01-05',.91)]);c.commit();c.close();c=sqlite3.connect(p);q='select value from obs where available<=? order by available desc limit 1';assert c.execute(q,('2020-01-03',)).fetchone()==(.9,);assert c.execute(q,('2020-01-06',)).fetchone()==(.91,);assert c.execute(q,('2020-01-01',)).fetchone() is None
```
3 assertions PASS after reopen; single synthetic series only, not native TaskStore, not generic multi-series PIT. No real data.
Decision: retain TaskStore authority, consider independent read-only analytics sidecar only when needed; OpenBB provider-specific adapters and Frankfurter conditional, no new production dependency. Preserve source ID, raw hash, license scope, observed/available/retrieved/revision times, units, instrument ID; reject unknown availability for strict PIT. Native TaskStore source compatibility, dependency closure, fixed upstream source/license audit and actual market requests remain HOLD. No PRD/frozen/runtime modifications or Dot instructions.