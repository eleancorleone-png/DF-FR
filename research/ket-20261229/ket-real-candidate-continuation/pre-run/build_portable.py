import argparse,hashlib,json,os,shutil,difflib
from pathlib import Path
ap=argparse.ArgumentParser();ap.add_argument("--root",type=Path,required=True);ap.add_argument("--base",type=Path,required=True);a=ap.parse_args();ROOT=a.root;BASE=a.base
def sha(data):return hashlib.sha256(data).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
os.umask(0o077)
old=json.loads((BASE/"source-map.json").read_bytes())["new"]
assert len(old)==74 and all(sha((BASE/"candidate"/p).read_bytes())==h for p,h in old.items())
D=ROOT/"candidate"
D.mkdir(exist_ok=False)
for name in old:
 x=D/name;x.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(BASE/"candidate"/name,x)
P=D/"src/df_fr_runtime"
m=P/"source_bound_portfolio.py";s=m.read_text();original=s
h_old=sha(m.read_bytes())
assert h_old=="7e31b662af4d5fbeedfbee973f8a88f963eee6277b12bab944861a386035dd2d"
F=json.loads(r'''{"profiles":{"hold5":{"target_file_sha256":"dd10a742719bf84f3718ee8b254ec8daea949125492b0ff97cb82f05fe1bd188","target_expression_sha256":"ba3a0d944633d00dee80c330eccf1ba2ef01b2f55c1eff156633826e7a675475","asset_id":"URA-EBR-R-FABER-INDUSTRY10-HOLD5-20261228-1","asset_content_hash":"fa41338b081001d073ced9f26c3f21aac8699087838dc32fe831376d68f896eb","policy_id":"COMBO_TOP3_HOLD5"},"equal":{"target_file_sha256":"fd5f80824d181cd3b5077f88817214a863d3bd50fd11a42fa78fca7e394c24a3","target_expression_sha256":"3fb7ce53b7f6da4400171692d1ab512b9e3695c13da15382beb1922ea8b2fe4f","asset_id":"URA-EBR-R-FABER-INDUSTRY10-ROTATION-20261228-1","asset_content_hash":"4ea7c81720a14b4f4f2ec0085b1f2e32abd1c3da6acb2f59390ff022a8db7a70","policy_id":"EQUAL10_COMPARATOR"}},"prior":{"hold5":{"ann_total_mean_vol_ratio":0.8933855749023939,"ann_vol_sample":0.2043262674157686,"annual_gross_drift_l1":2.8500245095941095,"annual_membership_oneway":1.2203389830508475,"cagr":0.17492515365593375,"max_month_end_dd":-0.19800532043696306,"months":60,"paper_style_sharpe_3_81":0.6696405478670946},"equal":{"ann_total_mean_vol_ratio":0.7575633634447566,"ann_vol_sample":0.19392834640324683,"annual_gross_drift_l1":0.6028602787314852,"annual_membership_oneway":0,"cagr":0.1362988542536998,"max_month_end_dd":-0.2311774605615592,"months":60,"paper_style_sharpe_3_81":0.506366686845816}}}''')
def rep(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a));s=s.replace(a,b)
# Shared PROFILE contains the original strict contract; two added entries override only
# target identity and reviewed mechanism fields. Same source, panel, cost, clock, units.
insert='''\nPROFILES={PROFILE["policy_id"]:PROFILE}\nPROFILE_IDS={PROFILE["policy_id"]:PROFILE_ID}\nPRIORS={PROFILE["policy_id"]:PRIOR}\n'''
for arm,p in F["profiles"].items():
 k=p["policy_id"]
 insert+=f'PROFILES[{k!r}]={{**PROFILE,**{p!r}}}\nPROFILE_IDS[{k!r}]={"FABER_"+arm.upper()+"_EXPOSED_2020_24_25BP"!r}\nPRIORS[{k!r}]={F["prior"][arm]!r}\n'
insert+='''def select_profile(target):\n try:k=target["body"]["mechanism"]["policy_id"];p=PROFILES[k]\n except (KeyError,TypeError):raise ResearchExperimentError("UNREVIEWED_POLICY")\n return p\n'''
rep('def need(ok,msg):',insert+'\ndef need(ok,msg):')
rep(' b=target["body"];m=b["mechanism"]\n need(digest(panel)==PROFILE["panel_sha256"] and digest(target)==PROFILE["target_file_sha256"] and target["target_expression_sha256"]==PROFILE["target_expression_sha256"],"REVIEWED_PROFILE_PINS")',' b=target["body"];m=b["mechanism"];profile=select_profile(target)\n need(digest(panel)==profile["panel_sha256"] and digest(target)==profile["target_file_sha256"] and target["target_expression_sha256"]==profile["target_expression_sha256"],"REVIEWED_PROFILE_PINS")')
rep(' need(m=={"asset_id":PROFILE["asset_id"],"asset_content_hash":PROFILE["asset_content_hash"],"policy_id":PROFILE["policy_id"],"implementation_sha256":KERNEL_SHA,"protocol_sha256":PROFILE["rule_protocol_sha256"]},"REVIEWED_MECHANISM")',' need(m=={"asset_id":profile["asset_id"],"asset_content_hash":profile["asset_content_hash"],"policy_id":profile["policy_id"],"implementation_sha256":KERNEL_SHA,"protocol_sha256":profile["rule_protocol_sha256"]},"REVIEWED_MECHANISM")')
rep(' validate_inputs(target,panel)\n return {"schema":SCHEMA',' validate_inputs(target,panel);profile=select_profile(target);pid=PROFILE_IDS[profile["policy_id"]]\n return {"schema":SCHEMA')
rep('"run_id":"source-bound-faber-strict-25bp-001"','"run_id":"reviewed-pair-"+profile["policy_id"].lower().replace("_","-")+"-25bp-001"')
rep('"protocol_sha256":digest(PROFILE),"profile_id":PROFILE_ID,"profile_sha256":digest(PROFILE)','"protocol_sha256":digest(profile),"profile_id":pid,"profile_sha256":digest(profile)')
rep(' def panel(self):return json.loads(self.panel_bytes)\n def plan(self):',' def panel(self):return json.loads(self.panel_bytes)\n def profile(self):return select_profile(self.target())\n def plan(self):\n  profile=self.profile();pid=PROFILE_IDS[profile["policy_id"]]')
rep('"profile_id":PROFILE_ID,"profile_sha256":digest(PROFILE)','"profile_id":pid,"profile_sha256":digest(profile)')
rep('"target_expression_sha256":PROFILE["target_expression_sha256"],"target_file_sha256":PROFILE["target_file_sha256"]','"target_expression_sha256":profile["target_expression_sha256"],"target_file_sha256":profile["target_file_sha256"]')
rep(' need(type(target_raw) is bytes and type(panel_raw) is bytes and sha256(target_raw).hexdigest()==PROFILE["target_file_sha256"] and sha256(panel_raw).hexdigest()==PROFILE["panel_sha256"],"CAPTURE_EXACT_BYTES")',' need(type(target_raw) is bytes and type(panel_raw) is bytes and len(target_raw)<=LIMIT_BYTES and len(panel_raw)<=LIMIT_BYTES,"CAPTURE_BYTES")\n target=json.loads(target_raw);profile=select_profile(target)\n need(sha256(target_raw).hexdigest()==profile["target_file_sha256"] and sha256(panel_raw).hexdigest()==profile["panel_sha256"],"CAPTURE_EXACT_BYTES")')
rep(' m=actual(s);need(close(m,oracle(s)) and close(m,PRIOR),"SOURCE_BOUND_ECONOMIC_PARITY");return wrap(s,m)',' m=actual(s);need(close(m,oracle(s)) and close(m,PRIORS[s.profile()["policy_id"]]),"SOURCE_BOUND_ECONOMIC_PARITY");return wrap(s,m)')
rep('return close(m,oracle(s)) and close(m,PRIOR) and canonical(r)==canonical(wrap(s,m))','return close(m,oracle(s)) and close(m,PRIORS[s.profile()["policy_id"]]) and canonical(r)==canonical(wrap(s,m))')
# actual/oracle shared unchanged and still use common cost.
assert s[s.index("def actual(s):"):s.index("def wrap(s,m):")]==original[original.index("def actual(s):"):original.index("def wrap(s,m):")]
m.write_text(s,encoding="utf-8",newline="\n")
h=sha(m.read_bytes())
r=P/"research_experiment.py";txt=r.read_text();assert txt.count(h_old)==1;r.write_text(txt.replace(h_old,h),encoding="utf-8",newline="\n")
for f in (D/"pyproject.toml",P/"__init__.py"):
 v=f.read_text();a="0.5.14.post3+ura170.1.ebr05.faber1.ket01.sourcebound2";assert v.count(a)==1;f.write_text(v.replace(a,a+".pair1"),encoding="utf-8",newline="\n")
new={str(p.relative_to(D)):sha(p.read_bytes()) for p in D.rglob("*") if p.is_file()}
changed=sorted(k for k in old if new[k]!=old[k])
assert set(changed)=={"src/df_fr_runtime/source_bound_portfolio.py","src/df_fr_runtime/research_experiment.py","src/df_fr_runtime/__init__.py","pyproject.toml"}
for p in changed:
 if p.endswith(".py"):compile((D/p).read_bytes(),p,"exec")
patch="".join("".join(difflib.unified_diff((BASE/"candidate"/p).read_text().splitlines(True),(D/p).read_text().splitlines(True),"a/"+p,"b/"+p)) for p in changed)
(ROOT/"extension.patch").write_text(patch,encoding="utf-8",newline="\n")
(ROOT/"source-map.json").write_bytes(canonical({"old":old,"new":new,"changed":changed,"same_math":True}))
print(json.dumps({"status":"PREPARED","changed":changed,"new_module_sha256":h,"patch_sha256":sha((ROOT/"extension.patch").read_bytes()),"map_sha256":sha((ROOT/"source-map.json").read_bytes()),"old_unchanged":all(sha((BASE/"candidate"/p).read_bytes())==v for p,v in old.items())}))

