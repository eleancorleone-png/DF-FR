import sys,pathlib,json,os,urllib.error
sys.path.insert(0,'/home/northstarlab/df-fr-market-scale-um-directory-r1-20261230-private')
import directory as d
D=pathlib.Path(__file__).resolve().parent;n=0
def ck(x):
 global n
 assert x
 n+=1
for k,v in {'directory.py':'fec7ea227d359a60fc5e687eba69b95369866aeb2c8b2e995f0e0673f6f9fc47','preflight.py':'60b1b563597af855314479eff3a5facd6602566391310ff33dd1cb9c8b4999f7','preflight-technical.json':'953ff862a94f8d34f1d076666aed9d8e699e6623ba91f4652f0f2de378cf3ec4'}.items():ck(d.sha(d.R/k)==v)
u,p,s,S,sp,c,P,snap=d.modules()
pins,excluded=d.collect_exclusions(sp,c,P)
ck(len(pins)==9 and len(excluded)==41 and c.FROZEN<=excluded)
b=c.private(sp.R/'binding.private.json');ck(len(b['symbols'])==30 and {q[:-4] for q in b['symbols']}<=excluded)
ck(not d.urllib.request.getproxies() and d.sha(d.SN.parent/'universe.py')==snap.PINS['universe.py'])
ck(d.UM_GET==u.UM_GET=='https://fapi.binance.com/fapi/v1/exchangeInfo' and d.CM_GET==u.CM_GET=='https://dapi.binance.com/dapi/v1/exchangeInfo')
ck(d.auth()['request_budget']==2 and d.auth()['no_retry'] is True and d.auth()['directory_only'] is True and d.MAX_BYTES==16777216 and d.MAX_SECONDS==25 and d.PAIR_SPAN==60*10**9 and d.AGE==600*10**9)
ck(not any((d.R/x).exists() for x in ('directory-authorized.json','directory-attempt.json','UM-raw.private.json','CM-raw.private.json','batch-prelock.private.json','technical.json')))
# No network or writes. Exercise actual runner with malformed first accepted HTTP response
# and specific geographic/rate refusal. Both must stop before second and reserve first.
original={k:getattr(d,k) for k in ('private','collect_exclusions','save','capture_one','modules')}
try:
 d.private=lambda _:d.auth();d.collect_exclusions=lambda *_:({},set());d.modules=lambda:(u,p,s,S,sp,c,P,snap)
 for failure in ('shape','451','429'):
  saw=[]
  d.save=lambda f,x:saw.append(f.name)
  def capture(snap,role,url,epoch,boot):
   saw.append(role)
   if failure=='shape':return b'{"symbols":[]}',{}
   raise urllib.error.HTTPError(url,int(failure),'fixture',None,None)
  d.capture_one=capture
  v=d.run()
  ck(v['requests']==1 and v['status']=='HOLD_ACTUAL_DUAL_DIRECTORY_NO_RETRY' and saw==['directory-attempt.json','UM','technical.json'])
  if failure!='shape':ck(v['reason']=='HTTP_'+failure)
finally:
 for k,v in original.items():setattr(d,k,v)
out={'status':'GO_TWO_DIRECTORY_GETS_ONLY_NO_LIVE_ADMISSION','checks':n,'excluded_count':len(excluded),'source_identity_paths':len(pins),'active_spot_cohort_excluded':30,'first_shape_or_region_or_rate_failure_stops':True,'network_requests_this_check':0,'market_values_read':0,'auth_created':0,'real_orders':0}
print(json.dumps(out,sort_keys=True))
with (D/'cold-technical.json').open('x') as f:json.dump(out,f,sort_keys=True);f.flush();os.fsync(f.fileno())

