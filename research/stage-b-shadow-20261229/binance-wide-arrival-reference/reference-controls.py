import reference as m,json,copy
from decimal import Decimal
rows=[]
for i in range(12):
 a=120000+i*60000;b=a+59999;e=b+2;c=str(Decimal(i+1)/Decimal('100000001'))
 z={'e':'kline','E':e,'s':'SOLUSDT','k':{'s':'SOLUSDT','i':'1m','x':True,'t':a,'T':b,'o':c,'h':c,'l':c,'c':c,'v':'1','q':'1'}}
 rows.append({'record_index':i+1,'received_wall_ns':1,'received_mono_ns':100+i*100,'connected_wall_ns':1,'connected_mono_ns':1,'event_ms':e,'open_ms':a,'close_inclusive_ms':b,'end_exclusive_ms':b+1,'payload':z,'wire_text':json.dumps(z),'raw_cross_clock_strict_diagnostic_pass':False})
ds=[];cs=[]
for i in range(6,11):
 mono=rows[i-1]['received_mono_ns']
 ds.append({'schema':'DF-FR.ARRIVAL.WIDE.TARGET.DECISION.v1','scope':'ARRIVAL_WIDE_REFERENCE_ONLY','after_record_index':i,'prior_receive_mono_ns':mono,'decisions':m.signal_targets(rows[:i]),'decision_mono_ns':mono+10,'real_orders':0,'virtual_fills':False})
 cs.append({'schema':'DF-FR.ARRIVAL.WIDE.TARGET.COMMIT.v1','after_record_index':i,'prior_receive_mono_ns':mono,'decision_mono_ns':mono+10,'decision_committed_mono_ns':mono+20})
book,n=m.reference_ledger(rows,ds,cs);assert n==720 and len(book)==24 and all(len(x['steps'])==5 for x in book.values())
checks=1
for q,fn in [('warmup',lambda:m.signal_targets(rows[:5])),('extra_decision',lambda:m.signal_targets(rows[:11]))]:
 try:fn()
 except AssertionError:checks+=1
 else:raise AssertionError(q)
for issue in ('late','wrong_target','noncontig','dup','wrong_payload','missing_candidate'):
 a,b,c=copy.deepcopy(rows),copy.deepcopy(ds),copy.deepcopy(cs)
 if issue=='late':c[0]['decision_committed_mono_ns']=rows[6]['received_mono_ns']
 if issue=='wrong_target':b[0]['decisions'][0]['target']='1'
 if issue=='noncontig':a[1]['open_ms']+=60000
 if issue=='dup':a[1]['received_mono_ns']=a[0]['received_mono_ns']
 if issue=='wrong_payload':a[1]['payload']['k']['c']='4'
 if issue=='missing_candidate':b[0]['decisions'].pop()
 try:m.reference_ledger(a,b,c)
 except (AssertionError,ValueError,KeyError):checks+=1
 else:raise AssertionError(issue)
out={'status':'PASS_SYNTHETIC_WIDE_REFERENCE_CONTROLS','arithmetic_checks':n,'guard_checks':checks,'market_connections':0,'economic_values_output':0}
m.exclusive('reference-controls.json',out);print(json.dumps(out))
