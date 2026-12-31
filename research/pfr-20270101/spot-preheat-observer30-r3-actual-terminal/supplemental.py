import os,sys,sqlite3,json,math,re,stat,subprocess
from decimal import Decimal as D,localcontext
from pathlib import Path
os.umask(0o077)
A=Path.home()/'df-fr-pfr-spot-preheat-observer30-20270101-r3-private'; R=A/'native-run-private'
W=Path.home()/'df-fr-resident-observer-pfr-spot-preheat30-20270101-private'
S=Path.home()/'df-fr-pfr-spot-preheat-resident-20270101-private-r3'/'lane-000'/'live.sqlite'
OUT=Path.home()/'df-fr-pfr-spot-preheat-observer30-20270101-r3-actual-independent-cold'
OUT.mkdir(mode=0o700)
source=Path('/dev/stdin')
checks=0
stage='custody'
def ck(x):
 global checks
 assert x;checks+=1
def rc(p):
 s=p.lstat();ck(stat.S_ISREG(s.st_mode) and s.st_uid==os.getuid() and stat.S_IMODE(s.st_mode)==0o600);return json.loads(p.read_bytes())
def conn(p):
 q=sqlite3.connect(p.as_uri()+'?mode=ro',uri=True,timeout=3);q.execute('PRAGMA query_only=ON');return q
def near(a,b):return math.isclose(float(a),float(b),rel_tol=2e-10,abs_tol=2e-12)
def dec(x):return D(str(x))
try:
 for p in [A,R,W]:
  s=p.lstat();ck(stat.S_ISDIR(s.st_mode) and s.st_uid==os.getuid() and stat.S_IMODE(s.st_mode)==0o700)
 m=rc(W/'manifest.json'); su=rc(W/'submitted.json'); start=rc(W/'started.json'); ret=rc(W/'submission-return.json'); t=rc(W/'terminal.json')
 ck(su['status']=='SUBMITTED_ONCE' and start['status']=='STARTED_ONCE' and 0<su['mono_ns']<start['mono_ns'])
 ck(ret=={'status':'SYSTEMD_RUN_RETURN','returncode':0})
 ck(m['kind']=='ACTUAL_FUTURE' and m['candidate']==str(A/'observer.py') and m['fixture_mode'] is None)
 ck(t['service_result']=='success' and t['exit_code_kind']=='exited' and t['exit_status']=='0' and t['started'] and t['child_final_present'] and t['child_technical_present'] and not t['child_hold_present'])
 ck(not (R/'terminal-hold.json').exists())
 tech=rc(R/'technical.json');ck(tech==rc(R/'technical-candidate.json'))
 ck(rc(R/'final-witness.json')=={'status':'FINAL_GUARDED_REFERENCE_PILOT'})
 marker=rc(R/'preheat-marker.private.json');arm=rc(R/'preheat-armed.private.json')
 stage='chronology'
 with conn(R/'native.sqlite') as db:
  ck(db.execute('PRAGMA integrity_check').fetchone()==('ok',))
  z=db.execute('SELECT i,source_index,source_receive,source_witness,source_seq,state,receipt,witness,witness_done FROM commits ORDER BY i').fetchall()
 ck(len(z)==30 and all(x[7] and x[8] for x in z))
 ck(len(marker['rows'])==49 and start['mono_ns']<marker['startup_cut']<arm['armed_mono_ns']<z[0][2])
 g,s=map(int,re.fullmatch(r'GEN-(\d+)-SEG-(\d+)',marker['session']).groups())
 with conn(S) as db:
  db.execute('BEGIN')
  raw=db.execute('SELECT seq,open_ms,event_ms,record_index,received_mono,bar,receipt,witness_mono FROM observations WHERE generation=? AND segment=? AND record_index BETWEEN ? AND ? ORDER BY record_index',(g,s,marker['rows'][0]['index'],z[-1][1])).fetchall()
  db.rollback()
 ck(len(raw)==79)
 for i,x in enumerate(raw):
  ck(x[6] and json.loads(x[6])=={'record_index':x[3],'scope':'PFR_SPOT_SOURCE_ONLY_NO_ECONOMICS'})
  b=json.loads(x[5]);ck(b['x'] is True and b['t']==x[1] and b['T']==x[1]+59999 and x[2]>=b['T'] and x[7]>x[4])
  if i:ck(x[1]==raw[i-1][1]+60000 and x[3]==raw[i-1][3]+1 and x[0]>raw[i-1][0] and raw[i-1][7]<x[4])
  if i<49:
   q=marker['rows'][i];ck((x[0],x[3],x[4],x[7])==(q['seq'],q['index'],q['received'],q['witness']))
  else:
   q=z[i-49];ck((x[0],x[3],x[4],x[7])==(q[4],q[1],q[2],q[3]) and q[3]<q[7]<q[8])
   if i<78:ck(q[8]<raw[i+1][4])
 stage='independent_decimal_reference_arithmetic'
 wealth={};weights={};targetdraft={};n=0
 with localcontext() as context:
  context.prec=60
  for j,q in enumerate(z):
   state=json.loads(q[5]);rec=json.loads(q[6]);d=rec['decision'];targetdraft[q[0]]=d['paired_draft']['targets'];st=rec['settlement']
   if j<2:ck(st is None);continue
   ck(st['origin']==q[0]-2 and st['reference_start']==q[0]-1 and st['reference_end']==q[0])
   p1=D(json.loads(raw[49+j-1][5])['c']);p2=D(json.loads(raw[49+j][5])['c'])
   p=p2/p1;ck(near(p-1,st['movement']))
   fee=dec(state['paired']['fee'])
   for key,val in targetdraft[q[0]-2].items():
    w=weights.get(key,D(0));v=wealth.get(key,D(1));tar=dec(val)
    # Independently calculate pre-move risky/cash components and turnover fee.
    move_cash=D(1)-tar;move_risky=tar*p;total=move_cash+move_risky
    turnover=2*abs(w-tar);multiplier=(D(1)-fee*turnover)*total
    wealth[key]=v*multiplier;weights[key]=move_risky/total
    armrow=st['paired']['arms'][key]
    ck(near(armrow['net'],multiplier-1) and near(armrow['wealth'],wealth[key]) and near(armrow['turn'],turnover))
    n+=1
  ck(n==140 and len(wealth)==5)
  ck(all(near(state['paired']['joint'][key]['wealth'],v) for key,v in wealth.items()))
  ck(tech['decision_locks']==30 and tech['paired_all_arm_prefix']==28 and tech['pending_unscored_decisions']==2)
 result={'status':'PASS_ACTUAL_PFR_30_COLD_REFERENCE_ONLY','supplemental_checks':checks,'source_rows_matched':79,'fresh_decision_locks':30,'fully_paired_intervals':28,'reference_arm_arithmetic_pairs':n,'pending_unscored':2,'wrapper_normal_exit_verified':True,'economic_values_output':0,'raw_values_output':0,'private_hashes_output':0,'new_requests':0,'qualification':'NOT_EVALUATED','tradability':'NOT_EVALUATED'}
 (OUT/'supplemental-technical.json').write_text(json.dumps(result,sort_keys=True)+'\n')
 print(json.dumps(result,sort_keys=True))
except Exception as ex:
 print('HOLD_SUPPLEMENTAL',stage,type(ex).__name__,checks);sys.exit(1)
