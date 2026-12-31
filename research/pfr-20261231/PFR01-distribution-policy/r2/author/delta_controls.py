import importlib.util, pathlib, json, copy
import distribution_policy as n
base=n.ROOT.with_name(n.ROOT.name.removesuffix('-r2'))
spec=importlib.util.spec_from_file_location('old',base/'distribution_policy.py'); old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
p=n.plan(); locked=n.read('forecast-lock.json.gz',True); md=n.read('models.json')
path=copy.deepcopy(locked['paths'][0]);model=md['models'][0]['model']; scene=p['scenes'][0];c=scene['fee_per_l1_bp']/10000
path['seed']+=123456
xs=old.context_sequence(path['seed'],p['validation_n'])
path['rows']=[old.forecast(model,{**old.tick(j+p['dev_n']),'context':x},c,p['support_bp']) for j,x in enumerate(xs)]
assert len(old.score_path(p,scene,path,model)[1])==p['validation_n']
checks=1
def reject(f,reason):
 global checks
 try:f()
 except ValueError as e: assert str(e)==reason,(str(e),reason);checks+=1
 else:raise AssertionError(reason)
reject(lambda:n.score_path(p,scene,path,model),'PLAN_SEED')
b=copy.deepcopy(locked['paths']);b[0]=path
reject(lambda:n.check_keys(p,b,p['validation_seed_base']),'PLAN_SEED')
b=copy.deepcopy(locked['paths']);b[1]=copy.deepcopy(b[0])
reject(lambda:n.check_keys(p,b,p['validation_seed_base']),'PLAN_TUPLES')
b=copy.deepcopy(locked['paths']);b[0],b[1]=b[1],b[0]
reject(lambda:n.check_keys(p,b,p['validation_seed_base']),'PLAN_TUPLES')
b=copy.deepcopy(md['models']);b[1]=copy.deepcopy(b[0])
reject(lambda:n.check_keys(p,b),'PLAN_TUPLES')
b=copy.deepcopy(md['models']);b[0]['path']=False
reject(lambda:n.check_keys(p,b),'PLAN_TUPLE_TYPE')
reject(lambda:n.score_cli(p,None),'EXPECTED_LOCK_PIN_REQUIRED')
reject(lambda:n.score_cli(p,'0'*64),'EXTERNAL_LOCK_MISMATCH')
oldres=json.loads((base/'results.json').read_bytes());r=n.read('results.json')
assert oldres['path_results']==r['path_results'] and oldres['aggregate']==r['aggregate'];checks+=2
for f in ['dev-raw.json.gz','settlement-raw.json.gz']:
 assert (base/f).read_bytes()==(n.ROOT/f).read_bytes();checks+=1
assert r['prospective_inference']=='UNKNOWN' and r['lock_pin_status']=='CALLER_SUPPLIED_MATCH_NOT_AUTHORITY';checks+=1
print(json.dumps({'schema':'PFR01_R2_AUTHOR_DELTA','checks':checks,'r1_offplan_coherent_seed':'ACCEPTED','r2_offplan':'REJECTED','economic_path_results':'EXACT_EQUAL_R1','raw_dev_and_settlement':'BYTE_IDENTICAL_R1','prospective_inference':'UNKNOWN','no_real_data_or_requests':True},sort_keys=True))
