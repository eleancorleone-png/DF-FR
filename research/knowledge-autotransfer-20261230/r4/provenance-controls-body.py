controls=[]
def reject(name,path=None,ref=None):
 o=copy.deepcopy(bs[0]);p=o["components"][0]["provenance"][0]
 if path is not None:p["path"]=path
 if ref is not None:p["ref"]=ref
 try:parse(canon(o));raise AssertionError("accepted "+name)
 except ValueError as e:need(str(e)=="SOURCE_REF","unexpected rejection")
 controls.append(name)
for name,path in [("absolute","/research/a.py"),("backslash","research/a\\b.py"),("dot","research/./a.py"),("traversal","research/../schemas/a.json"),("double_slash","research//a.py"),("trailing_slash","research/a/"),("root_only","schemas/"),("subtree_escape","runtime/src/df_fr_runtime/../outside.py"),("other_namespace","docs/a.md"),("runtime_outside","runtime/src/other/a.py"),("newline","research/a\nb.py"),("nul","research/a\x00b.py"),("c1_control","research/a\x85b.py")]:reject(name,path=path)
reject("wrong_ref_nonhex",ref="z"*40);reject("wrong_ref_short",ref="abcdef")
# A metadata path permitted for provenance does not permit compilation or source access.
o=copy.deepcopy(bs[0]);o["components"][0]["provenance"][0]["path"]="schemas/research-asset-contract-v0.1.json";aa,hh=compiled(parse(canon(o)),sources)
need(any(x["id"]=="rsi2" and x["reason"]=="PRIMARY_SOURCE_NOT_FIXED" for x in hh),"metadata_to_execution");controls.append("metadata_namespace_not_adapter")
print(canon({"batch_sha256":digest(b),"merged_canonical_bytes":len(merged),"input_batch_hashes":[digest(x) for x in bs],"input_raw_sha256":[sha(x.encode()) for x in raw],"parsed":len(b["components"]),"parsed_batch_counts":[len(x["components"]) for x in bs],"compiled":[x[0]["id"] for x in a.values()],"held":h,"declared_status_counts":counts,"provenance_controls":controls,"market":0,"execution":0,"synthetic_economics_rerun":False,"additional_source_fetches":0}).decode())