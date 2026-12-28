from pathlib import Path
import hashlib,json,shutil,difflib
h=Path.home(); old=h/'df-fr-runtime-unified-candidate-20261228-private/post3'; clone=h/'df-fr-ura170-topic-data-candidate-20261229-private'; out=h/'df-fr-ura170-packaged-candidate-20261229-private'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def tree(p):return {str(x.relative_to(p)):sha(x) for x in p.rglob('*') if x.is_file() and '__pycache__' not in x.parts}
def check(v,r):
 if not v:raise ValueError(r)
orig=old/'candidate/src/df_fr_runtime'; prior=clone/'candidate/df_fr_runtime'
before=tree(orig); pbefore=tree(prior)
package_pin={'ura_reference.py':'077199f5efc7bc300c892b4b694823e9c63ece2b1108007bb692bbbd7d233d51','cli.py':'c1ed3f3db6b863b7041d7c9aae63c6c3c51b2eb26a15bbe9f03a7430c3aa8fe0','reviewed-topic-catalog.json':'332feea90d5d87e1bcbf13d03895e7baa37b90cd9f26709798aaee5c889c9d6b'}
check(all(pbefore[k]==v for k,v in package_pin.items()),'CLONE_PIN')
check(set(pbefore)==set(before)|{'reviewed-topic-catalog.json'} and all(pbefore[k]==v for k,v in before.items() if k not in package_pin),'EXACT_CLONE_SCOPE')
check(sha(old/'candidate/pyproject.toml')=='2055357a0fb26f4bc5682004e535fc574395a531f99bd80871bfc4c49c364d25','PYPROJECT_PIN')
out.mkdir(mode=0o700); dest=out/'source'; dest.mkdir(); (dest/'src').mkdir()
shutil.copytree(prior,dest/'src/df_fr_runtime',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
for n in ('pyproject.toml','README.md'):shutil.copy2(old/'candidate'/n,dest/n)
version='0.5.14.post3+ura170.1'
changes={}
def edit(path,pairs):
 p=dest/path; a=p.read_text(); b=a
 for x,y in pairs:
  check(b.count(x)==1,'EDIT_SCOPE:'+str(path)); b=b.replace(x,y)
 p.write_text(b);changes[path]=''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),fromfile='before/'+path,tofile='after/'+path))
edit('pyproject.toml',[('version = "0.5.14.post3"','version = "'+version+'"'),('"match_fixture_protocol.json"]','"match_fixture_protocol.json", "reviewed-topic-catalog.json"]')])
edit('src/df_fr_runtime/__init__.py',[('"0.5.14.post3"','"'+version+'"')])
edit('src/df_fr_runtime/cli.py',[("p.add_argument('--ura-manifest-sha256');","p.add_argument('--ura-manifest-sha256');p.add_argument('--ura-topic-catalog-sha256');"),("ns.capture_progress_index_sha256)","ns.capture_progress_index_sha256,ura_topic_catalog_pin=ns.ura_topic_catalog_sha256)")])
edit('src/df_fr_runtime/projection.py',[('capture_progress_pin=None):','capture_progress_pin=None,ura_topic_catalog_pin=None):'),("if (ura_root is None)!=(ura_pin is None):","if ura_topic_catalog_pin is not None and ura_root is None:raise ProjectionError('URA_CATALOG_REQUIRES_REFERENCE')\n    if (ura_root is None)!=(ura_pin is None):"),('load(ura_root,ura_pin)','load(ura_root,ura_pin,ura_topic_catalog_pin)'),("        domains['research'] += [row('ura-base-assets'","        if ura_topic_catalog_pin is not None:source_types['ura-reference']['topic_catalog_sha256']=ura_topic_catalog_pin\n        domains['research'] += [row('ura-base-assets'")])
check(tree(orig)==before and tree(prior)==pbefore,'SOURCE_CHANGED')
pins={'original_package':before,'source_clone':pbefore,'new_source':tree(dest),'new_diff_files':list(changes),'version':version,'scope':'ISOLATED_POST3_DERIVATIVE_NOT_POST4_OR_PRODUCTION'}
(out/'source-pins.json').write_text(json.dumps(pins,sort_keys=True,indent=2)+'\n');(out/'source.diff').write_text(''.join(changes.values()))
print(json.dumps({'status':'PREPARED','version':version,'new_source_file_count':len(pins['new_source']),'source_pins_sha':sha(out/'source-pins.json'),'diff_sha':sha(out/'source.diff'),'changed':{k:sha(dest/k) for k in changes},'original_unchanged':True},sort_keys=True))
