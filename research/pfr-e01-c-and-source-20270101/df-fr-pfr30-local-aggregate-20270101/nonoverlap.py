"""Local only cohort overlap check; no values or identities returned."""
import sqlite3,json,os,stat,contextlib,sys
from pathlib import Path
H=Path.home()
C01=H/'df-fr-base-spot-observer-long-r1r2-20261231-private/native-run-private/native.sqlite'
PFR=H/'df-fr-pfr-spot-preheat-observer30-20270101-r3-private/native-run-private/native.sqlite'
def need(v):
 if not v:raise ValueError('HOLD')
def span(path,n,last):
 st=path.lstat();need(stat.S_ISREG(st.st_mode) and not path.is_symlink() and stat.S_IMODE(st.st_mode)==0o600 and st.st_uid==os.getuid())
 with contextlib.closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True,timeout=3)) as q:
  q.execute('PRAGMA query_only=ON');q.execute('BEGIN')
  need(q.execute('SELECT count(*) FROM commits').fetchone()==(n,))
  a=q.execute('SELECT state,witness_done FROM commits WHERE i=52').fetchone()
  b=q.execute('SELECT state,witness_done FROM commits WHERE i=?',(last,)).fetchone()
  need(a and b and type(a[1])is int and type(b[1])is int)
  # First settled interval starts at row51 close; last interval ends at
  # final witnessed row. Never disclose source timestamps or identities.
  x=json.loads(a[0])['rows'][-2]['close_ms'];y=json.loads(b[0])['rows'][-1]['close_ms']
  need(type(x)is int and type(y)is int and x<y);q.rollback();return x,y
def main():
 fd=os.dup(1);null=os.open(os.devnull,os.O_WRONLY);os.dup2(null,1);os.dup2(null,2);os.close(null)
 rc=1;status='HOLD_COHORT_NONOVERLAP'
 try:
  c=span(C01,191,240);p=span(PFR,30,79);need(c[1]<p[0] or p[1]<c[0]);status='PASS_DISTINCT_NONOVERLAP_C01_PFR30';rc=0
 except BaseException:pass
 with os.fdopen(fd,'w') as f:f.write(json.dumps({'status':status,'economic_values_output':0,'time_values_output':0,'raw_values_output':0,'private_hashes_output':0,'new_requests':0,'c02_read':False})+'\n')
 return rc
if __name__=='__main__':sys.exit(main())
