import json,sqlite3,hashlib,pathlib
from html.parser import HTMLParser
P=pathlib.Path(__file__).parent
sha=lambda b:hashlib.sha256(b).hexdigest()
f=json.loads((P/'freeze.json').read_bytes())
for n,h in f['sources'].items():assert sha((P/n).read_bytes())==h
r=json.loads((P/'control-result.json').read_bytes());p=json.loads((P/'projection.json').read_bytes())
x=json.loads((P/'positive.json').read_bytes())['rows']['rows']
with sqlite3.connect(f'file:{P/"local.db"}?mode=ro',uri=True) as db:
 assert db.execute('pragma integrity_check').fetchone()==('ok',)
 assert db.execute('select state,cursor,rev from job').fetchone()==('STOPPED',2,5)
 expect=[(i,sha(json.dumps(x[i],ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False).encode())) for i in range(2)]
 assert db.execute('select i,event_sha from effects order by i').fetchall()==expect
 assert db.execute('select count(*) from commands').fetchone()==(10,)
 assert db.execute('select count(*) from effects').fetchone()==(2,)
class Parser(HTMLParser):
 def __init__(self):super().__init__();self.ids=[]
 def handle_starttag(self,t,a):
  if t=='section':self.ids.append(dict(a)['id'])
h=Parser();h.feed((P/'index.html').read_text())
assert set(h.ids)==set(p)-{'sources'} and len(h.ids)==7
assert p['operations']['local_job_state']['state']=='STOPPED' and p['operations']['local_job_state']['cursor']==2
assert p['virtual_market']['virtual_submissions']==118 and p['virtual_market']['positive_fills']==51 and p['virtual_market']['real_orders']==0
assert p['global']['active_esa']==0 and p['global']['stage_A']=='HOLD' and p['global']['stage_B']=='NOT_RUN'
print(json.dumps({'status':'PASS_READ_ONLY_AUDIT','source_pins':len(f['sources']),'section_ids':h.ids,'effects':2,'command_ids':10,'sqlite_sha256':sha((P/'local.db').read_bytes()),'actual_browser':'NOT_RUN','M11':'HOLD'},sort_keys=True))
