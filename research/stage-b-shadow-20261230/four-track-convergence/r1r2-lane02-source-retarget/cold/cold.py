"""Independent exact lane02 fresh-cut source-only adaptation review."""
import sys,types,copy,time
from pathlib import Path
R=Path.home()/'df-fr-shadow-lane02-adapter-fresh-cut-20261230-private';sys.path.insert(0,str(R));import observer as W
N=0
def ck(x):
 global N
 assert x;N+=1
try:
 for p,h in [(R/'lane02.py','1cfc21dbf8d14c99ed757585447da16c029d49b845391b44a09996efaa84d24d'),(R/'observer.py','bd8af13f3f9701e7c94842281367d30b948584e0927f36171557814aff30e574'),(R/'controls.py','5d57891a9cc3f3c773fcfd160ebe5ac97b7a1da00865908f75865e6dc1984ef6'),(R/'technical.json','d199ef7dfea743e819aff8e20a587516e349ce93c3979e05353bb6edda8d2374')]:ck(W.h(p)==h)
 old=R.parent/'df-fr-shadow-lane02-adapter-20261230-private'
 ck(W.h(old/'observer.py')=='02dc148670b9886deedc834bdd1dc5b3730563eb4a4b66406195fa1cc1659c31' and (old/'lane02.py').read_bytes()==(R/'lane02.py').read_bytes())
 before=(old/'observer.py').read_text();expected=before.replace('df-fr-autonomous-lane03-observer-long-20261230-private/observer.py','df-fr-autonomous-lane03-observer-long-r1r2-20261230-private/observer.py').replace('39a60c42daccf4606331cea277ec0356a46481da141df4ebae6075da2540b61d','9bdc459c002089fb0f1c9465a1f21cffa523532e7470dee6a6d20cc4593ae44d').replace('ONE_LANE03_READ_ONLY_LONG_AUTO_REFERENCE_PILOT','ONE_LANE03_READ_ONLY_LONG_AUTO_REFERENCE_FRESH_CUT_PILOT').replace('ONE_LANE02_READ_ONLY_LONG_AUTO_REFERENCE_PILOT','ONE_LANE02_READ_ONLY_LONG_AUTO_REFERENCE_FRESH_CUT_PILOT')
 ck((R/'observer.py').read_text()==expected)
 ck(W.h(W.BASE)=='9bdc459c002089fb0f1c9465a1f21cffa523532e7470dee6a6d20cc4593ae44d')
 ck(not (R/'authorization.json').exists() and not (R/'native-run-private').exists())
 m=W.load();parent=types.ModuleType('exact_r1r1_parent');parent.__file__=str(W.BASE);exec(compile(W.BASE.read_bytes(),str(W.BASE),'exec'),parent.__dict__)
 ck(m.PINS[W.BASE]==W.BASE_PIN and m.PINS[W.LANE]==W.LANE_PIN)
 ck(len(m.PINS)==7 and len(parent.PINS)==5 and m.PINS=={**parent.PINS,W.BASE:W.BASE_PIN,W.LANE:W.LANE_PIN})
 ck(all(p.is_file() and not p.is_symlink() and W.h(p)==pin for p,pin in m.PINS.items()))
 ck(m.auth.__code__.co_code==parent.auth.__code__.co_code)
 ck('ONE_LANE02_READ_ONLY_LONG_AUTO_REFERENCE_FRESH_CUT_PILOT' in m.auth.__code__.co_consts and 'ONE_LANE03_READ_ONLY_LONG_AUTO_REFERENCE_FRESH_CUT_PILOT' not in m.auth.__code__.co_consts)
 ck(m.actual.__code__.co_code==parent.actual.__code__.co_code)
 ck(all(getattr(m,k).__code__.co_code==getattr(parent,k).__code__.co_code and getattr(m,k).__code__.co_consts==getattr(parent,k).__code__.co_consts for k in ('pending_ticket','ticket_for','wait_next','causal_category','prepare_preheat','durable_preheat','fresh_bootstrap','persist','warmup','advance_next','check_source_step')))
 ck((m.MAX_REFERENCE_BARS,m.MAX_FRESH,m.MAX_LATER,m.MAX_POPULATION,m.MAX_OBSERVATION_SECONDS,m.MAX_PENDING_WITNESS_NS)==(240,191,190,16,12060,10_000_000_000))
 a=m.source_module();b=parent.source_module()
 ck(a.LANE!=b.LANE and a.SERVICE!=b.SERVICE and a.source_unheld.__defaults__==(a.LANE,) and a.guard.__defaults__[-2:]==(a.service_witness,a.source_unheld))
 ck(a.snapshots.__globals__['pending_ticket'] is m.pending_ticket and b.snapshots.__globals__['pending_ticket'] is parent.pending_ticket)
 ck(all(getattr(a,k).__globals__ is a.snapshots.__globals__ for k in ('source_unheld','service_witness','guard','check_row','active_segment_matches')))
 ck(b.source_unheld.__defaults__==(b.LANE,) and b.guard.__defaults__[-2:]==(b.service_witness,b.source_unheld))
 c=m.build_consumer(True);p=parent.build_consumer(True)
 ck(c.COST==p.COST and c.MAX_BARS==p.MAX_BARS==240 and c.MAX_POP==p.MAX_POP==16 and c.START==p.START==50 and c.SCOPE==p.SCOPE)
 now=time.monotonic_ns();rx=now-10000;start={'rows':[{'source_index':1,'seq':1,'witness':rx-3000,'event':{'open_ms':60000,'event_ms':120000}}]}
 ticket=m.pending_ticket([(2,120000,180000,1,1,2,rx,None)],1,1,2,2,start,rx-2000,now)
 nxt={'generation':1,'segment':1,'offset':0,'rows':[{'source_index':2,'seq':2,'witness':now,'event':{'received_mono_ns':rx,'open_ms':120000,'event_ms':180000}}],'next_source_index':3}
 ck(m.ticket_for(nxt)==ticket['pending_witness'])
 t=m.pending_ticket([(2,120000,180000,1,1,2,rx,now-1000)],1,1,2,2,start,rx-2000,now-2000)
 ck(t['pending_witness']==ticket['pending_witness'] and t['observed_after_cut_witness']==now-1000 and 'rows' not in t)
 ck(not (R/'authorization.json').exists() and not (R/'native-run-private').exists())
 ck(m.causal_category(ValueError('private unknown'))=='UNKNOWN_EXCEPTION_HOLD')
 print({'status':'PASS_LANE02_FRESH_CUT_SOURCE_DELTA_ENGINEERING_ONLY','checks':N,'source_value_reads':0,'new_requests':0,'activation':'NOT_RUN','same_parent_guard':True,'same_budget':True,'actual_readiness':'NOT_EVALUATED_FRESH_SCOPE_REQUIRED','qualification':'NOT_EVALUATED'})
except Exception as e:print('HOLD_DELTA',type(e).__name__,'CHECKS',N);sys.exit(1)

