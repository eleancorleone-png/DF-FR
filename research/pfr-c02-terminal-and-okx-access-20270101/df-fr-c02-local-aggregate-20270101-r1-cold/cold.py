from pathlib import Path
import hashlib,ast,json
H=Path.home();R=H/'df-fr-c02-local-aggregate-20270101-r1'
PINS={R/'adapter.py':'3718812fcf0342655cfd9b86738a8986832286df6d3a3cb4f85b9a53619ecea6',R/'projection.py':'4d772f032d8cb953626d69ca9c3ea6ffa0e13c59da4df85dd8bf9c4b08e1c68e',R/'controls.py':'68f2975e455249fcae40dfc87cb29ef122c3c18c14a649d0a9d1d47838133de0',H/'df-fr-base-spot-observer-long-r1r2-cohort02-20270101-terminal-independent-cold/cold.py':'703a691c5bb9dd9de79ce74ae9b1a0cb6ab70f04af620064d61cf0901f910c70',H/'df-fr-c01-local-aggregate-20270101-r2/projection.py':'a7a6e30de0e4442ff2638c62e7ee05561b9684683cecbe7336f2181111c13be7',H/'df-fr-owner-local-economic-report-20270101-r4/renderer.py':'2d70d75e2ad95cc78bead38a2f44c3d3806447f973b4a1c206a085abafad86cc'}
n=0
def ck(x):
 global n
 assert x;n+=1
for p,h in PINS.items():ck(p.resolve()==p and hashlib.sha256(p.read_bytes()).hexdigest()==h)
a=(R/'adapter.py').read_text();p=(R/'projection.py').read_text();r=(H/'df-fr-owner-local-economic-report-20270101-r4/renderer.py').read_text();c=(H/'df-fr-base-spot-observer-long-r1r2-cohort02-20270101-terminal-independent-cold/cold.py').read_text()
for anchor in ("enumerate(rr,seqs[0]['index'])","x['event']['record_index']==seqs[0]['index']+i-1","list(range(50,241))","cold['c01_nonoverlap_verified'] is True","cold['prior_terminal_sha256']==sha(W/'terminal.json')","cold['prior_technical_sha256']==sha(D/'technical.json')","'last_source_index':rows[-1][1]","q.execute('PRAGMA query_only')","os.dup2(null,1);os.dup2(null,2)"):
 ck(anchor in a)
for anchor in ("om['source']==marker['source']==b['source']","om['epoch']==marker['epoch']","orx<owit<odone<marker['startup_cut']<rows[0][2]","previous_open[0]<ev[49]['event']['open_ms']","'c01_nonoverlap_verified':True","os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW"):
 ck(anchor in c)
for anchor in ("disclosed=[];lifetimes=[]","'anonymous_long_lifetimes':lifetimes","'individual_lifetime_status':'WITHHELD_ALL_INDIVIDUAL_PATHS'","'NO_RAW_OR_TIME_SERIES'","R.save(OUT","R.private_input(OUT)==out"):
 ck(anchor in p)
ck('os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600' in r)
for x in (a,p):ck(not any(isinstance(node,(ast.Import,ast.ImportFrom)) and any(k in ast.unparse(node) for k in ('urllib','requests','socket','subprocess')) for node in ast.walk(ast.parse(x))))
status={'status':'GO_SOURCE_ONLY_C02_AGGREGATE_RETARGET','author_synthetic_checks':31,'independent_static_checks':n,'actual_reads':0,'actual_executions':0,'economic_values_output':0,'private_hashes_output':0,'new_requests':0,'real_orders':0}
print(json.dumps(status,sort_keys=True));(Path(__file__).parent/'cold-technical.json').write_text(json.dumps(status,sort_keys=True)+'\n')
