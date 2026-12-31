"""Static anchor proof only; no live entrypoint and no generated observer.
Check exactly which C02 seams need a future separate authorized candidate.
"""
from pathlib import Path
import hashlib,json
H=Path.home()
O=H/'df-fr-base-spot-observer-long-r1r2-cohort02-20270101-private/observer.py'
S=H/'df-fr-shared-arrival-journal-20261229-private/spot-service-r1/service.py'
W=H/'df-fr-resident-observer-wrapper-20261230-synthetic/wrapper.py'
PINS={O:'515787b03b31d7ce3186843e9f9fadacb21ad28f7050d8d4966488771ca7e1e5',S:'489904fdd65f70dd4d56dc97e1741ae217a606d5ca67984d6ad628395d734c49',W:'c97087a4bab038c91534cf7330030ede9abb73d16bd33ecd202e334cb4e54a7a'}
def pin(p):
 assert p.resolve()==p and p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest()==PINS[p]
 return p.read_text()
def verify():
 o,s,w=(pin(p) for p in PINS)
 anchors=[
 'MAX_REFERENCE_BARS=240','MAX_FRESH=MAX_REFERENCE_BARS-49','MAX_OBSERVATION_SECONDS=MAX_FRESH*60+600',
 'a=auth();module=build_consumer(True);source=source_module();b=source.source_binding();epoch=source.service_witness()',
 "validate_authorization(a,epoch,b,a['generation'],a['segment'],h(Path(__file__)),{str(k):v for k,v in PINS.items()})",
 "guard();cut=time.monotonic_ns();snap=source.snapshots(source.LANE/'live.sqlite',b,epoch,cut=cut);guard()",
 'preheat,snap=prepare_preheat(snap,cut)','preheat_authority=durable_preheat(run,preheat,snap,cut,epoch,source.store,guard)',
 'out=warmup(module,bootstrap);finished=time.monotonic_ns()', 'out=advance_next(module,db,item);finished=time.monotonic_ns()',
 "st=out['state'];q=module.paired.technical(st['paired']);safe=",
 "need(q['closed_decisions']==MAX_LATER-1 and later==MAX_LATER,'PILOT_OUTCOME_COUNT')",
 "source.store(run,'technical-candidate.json',safe);guard();source.active_segment_matches(source.LANE/'live.sqlite',snap);guard();source.store(run,'technical.json',safe);guard();source.store(run,'final-witness.json',{'status':'FINAL_GUARDED_REFERENCE_PILOT'})"
 ]
 assert all(o.count(a)==1 for a in anchors)
 assert 'CAPACITY=100000;ROTATE_SECONDS=23*3600;RECV_TIMEOUT=60' in s
 assert "a['runtime_s']==12090" in w and "a['fixture_mode'] is None" in w and "Restart=no" in w and "os.execv(PY" in w
 return {'status':'PASS_EXACT_STATIC_RETARGET_ANCHORS','anchors':len(anchors),'source_rotation_hours':23,'source_capacity':100000,'outer_runtime_seconds':12090,'actual_reads':0,'actual_requests':0,'actual_authorization':False,'generated_actual_observer':False}
if __name__=='__main__':print(json.dumps(verify(),sort_keys=True))
