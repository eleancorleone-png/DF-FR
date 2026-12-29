from pathlib import Path
import hashlib,json,duckdb,os
r=Path('/home/northstarlab/df-fr-fkd-openap-liq-20261229-private')
s=r.parent/'df-fr-fkd-openap-high52-20261229-private'
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
p=json.loads((r/'prelock.json').read_bytes());hold=json.loads((r/'hold-receipt.json').read_bytes())
assert h(r/'protocol.md')==p['protocol_sha256'] and h(r/'study.py')==p['study_sha256']
assert h(r/'prelock.json')==hold['prelock_sha256'] and h(s/'source.parquet')==p['source_sha256_expected']==hold['source_sha256']
c=duckdb.connect(':memory:',config={'threads':1,'memory_limit':'128MB','autoload_known_extensions':'false','autoinstall_known_extensions':'false'})
base="""WITH scoped AS (SELECT signalname,port,date,ret,signallag,Nlong,Nshort FROM read_parquet(?) WHERE signalname IN ('Illiquidity','BetaLiquidityPS','zerotrade1M') AND port IN ('01','02','03','04','05') AND year(date) BETWEEN 1990 AND 2019) """
v=c.execute(base+"""SELECT signalname,count(*),count(distinct year(date)*100+month(date)),count(*) FILTER (WHERE ret IS NULL OR NOT isfinite(ret)),count(*) FILTER (WHERE signallag IS NULL OR NOT isfinite(signallag)),count(*) FILTER (WHERE Nlong IS NULL OR NOT isfinite(Nlong) OR Nlong<=0 OR trunc(Nlong)!=Nlong),count(*) FILTER (WHERE Nshort IS NULL OR NOT isfinite(Nshort) OR Nshort<>0),min(date)::VARCHAR,max(date)::VARCHAR FROM scoped GROUP BY signalname ORDER BY signalname""",[str(s/'source.parquet')]).fetchall()
assert [list(row) for row in v]==hold['aggregate_diagnostics']
bad=c.execute(base+"""SELECT signalname, count(*) FILTER(WHERE signallag IS NULL),count(*) FILTER(WHERE isinf(signallag)),count(*) FILTER(WHERE isnan(signallag)),count(*) FILTER(WHERE ret<=-100) FROM scoped GROUP BY signalname ORDER BY signalname""",[str(s/'source.parquet')]).fetchall()
u=c.execute(base+"""SELECT count(*) FROM (SELECT signalname,year(date),month(date),port,count(*) AS n FROM scoped GROUP BY ALL HAVING n<>1)""",[str(s/'source.parquet')]).fetchone()[0]
gap=c.execute(base+"""SELECT count(*) FROM (SELECT year(date),month(date),count(distinct date) AS d,count(*) AS n FROM scoped GROUP BY ALL HAVING d<>1 OR n<>15)""",[str(s/'source.parquet')]).fetchone()[0]
assert u==gap==0
assert not (r/'economic-summary.json').exists() and hold['economic_kernel_executed'] is False
assert bad[0][1:]==(0,0,0,0) and bad[1][1:]==(0,0,0,0) and sum(bad[2][1:4])==57 and bad[2][4]==0
out={'status':'CONFIRM_HOLD_ORIGINAL_THREE_PROXY_SOURCE_CONTRACT','aggregate_diagnostics':v,'nonfinite_categories_null_inf_nan_ret_le_minus100':bad,'duplicate_group_keys':u,'incomplete_month_groups':gap,'source_sha256':hold['source_sha256'],'prelock_sha256':hold['prelock_sha256'],'no_economic_summary_present':True,'new_gets':0,'note':'No returns inspected or computed; source structural aggregates only. HOLD remains.'}
os.umask(0o077)
with (r/'independent-hold.json').open('x') as f:json.dump(out,f,indent=2);f.write('\n')
print(json.dumps(out))

