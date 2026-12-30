from collections import Counter
c=Counter()
def ck(ok,k):assert ok,k;c[k]+=1
for i in range(96):
 v=new._records[i];w=raw[i];p=hashlib.sha256(q.canon({'schema':q.SCHEMA,'binding':b,'rows':raw[:i+1]})).hexdigest()
 ck(v['source_receipt_pin']==p,'prefix_digest_independent')
 ck(v['source_row_commit_mono_ns']==w['commit_mono_ns'] and v['available_ms']==w['commit_wall_ms'] and v['decision_ms']>w['commit_wall_ms'] and v['decision_mono_ns']>w['commit_mono_ns'],'actual_clock_independent')
 for k,f in v['features'].items():
  if k.startswith('week.'):
   last=(i+1)//7*7-1
   ck(f['available_ms']==(None if last<0 else raw[last]['commit_wall_ms']),'weekly_completed_witness')
def bad(f):
 try:f()
 except (ValueError,TypeError,KeyError):return True
 return False
# Change only far-future valid OHLC value, recompute receipt pin, earlier snapshot must remain exact.
rr=copy.deepcopy(newrec);rr['rows'][-1]['ohlc'][1]=str(float(rr['rows'][-1]['ohlc'][1])+200)
t=q.build_from_receipt(a['r3'],a['core'],a['sources'],a['desc'],rr,q.dig(rr),b)
i=42;w=raw[i];ck(t.snapshot(i,w['commit_wall_ms']+1,w['commit_mono_ns']+1)==new._records[i],'future_suffix_identity')
# Non-monotonic decision relative to next receive fails even with valid wall clock.
fresh=q.build_from_receipt(a['r3'],a['core'],a['sources'],a['desc'],newrec,q.dig(newrec),b)
ck(bad(lambda:fresh.snapshot(i,w['commit_wall_ms']+1,raw[i+1]['received_mono_ns'])),'decision_at_next_receive_reject')
ck(bad(lambda:fresh.snapshot(i,w['end_exclusive_ms']+q.DAY,w['commit_mono_ns']+1)),'stale_wall_reject')
# Independently supplied expected binding prevents changed boot/product/cadence even if receipt rehashed.
for k,v in [('boot_id','WRONG'),('instrument','OTHER'),('product','FUTURES'),('timeframe_seconds',86400.0)]:
 rr=copy.deepcopy(rec);rr['binding'][k]=v
 ck(bad(lambda:q.build_from_receipt(a['r3'],a['core'],a['sources'],a['desc'],rr,q.dig(rr),b)),'expected_binding_reject')
print('COLD_INTAKE',sum(c.values()),dict(c),flush=True)
