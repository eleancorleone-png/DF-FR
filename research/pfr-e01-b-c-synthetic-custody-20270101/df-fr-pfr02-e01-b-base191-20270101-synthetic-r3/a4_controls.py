"""A4 numeric scenario on SYNTHETIC_ONLY native path, never actual observer."""
import controls,json,adapter
cfg=adapter.config(25)
assert list(cfg['quoted_bps'].values())==[50,10,25]
assert cfg['scope']=='SYNTHETIC_ONLY'
result=controls.run(240,240,25)
print(json.dumps({'status':'PASS_A4_25BP_SYNTHETIC_NATIVE_ONLY','checks':controls.n+2,'case':result,'actual_reads':0,'actual_requests':0,'actual_launch':False,'economic_values_output':0},sort_keys=True))
