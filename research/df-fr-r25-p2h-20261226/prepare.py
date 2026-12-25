import hashlib,json,pathlib
P=pathlib.Path('/tmp/df-fr-p2f-run');R=pathlib.Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
src=(P/'native_p2f.py').read_bytes();assert sha(src)=='e5cc04a1c7655a704a6ae49f5d2948feff9b2ff99bbd71281cc98ebdad51fa8a'
s=src.decode()
patches=[
("def expected(capital,depth,rule,rows,seq):","def expected(capital,depth,rule,rows,seq,depths):"),
("ledger=[];consumed={}","ledger=[];consumed={};last_depth={}"),
("c=int(source[6]);t=source[2];row=","c=int(source[6]);t=source[2];size=depths[i]*1000\n  for key in [('ASK',100*c+5),('BID',100*c-5)]:\n   if key in last_depth and last_depth[key]!=size:consumed.pop(key,None)\n   last_depth[key]=size\n  row="),
("available=depth*1000-prior;need(0<=available<=2000,'ORACLE_DEPTH')","available=size-prior;need(0<=available<=size,'ORACLE_DEPTH')"),
("def run_case(case,source_rows):","def run_case(case,source_rows,depths):"),
("need(len(CS)==len(seq) and len(CS) in (120,1000,10000,100000),'CASE_SIZE')","need(len(CS)==len(seq)==len(depths)==120 and all(type(x) is int and x in (2,3) for x in depths),'CASE_SIZE')"),
("dep==ask.size.as_decimal()==D(depth)","dep==ask.size.as_decimal()==D(depths[len(self.prefix)-1])"),
("Quantity.from_str(format(D(depth),'.6f'))","Quantity.from_str(format(D(depths[i]),'.6f'))"),
("oracle=expected(capital,depth,rule,source_rows,seq)","oracle=expected(capital,depth,rule,source_rows,seq,depths)"),
("'depth':depth,'rule':rule,'rows':actual","'depth':depths,'rule':rule,'rows':actual"),
]
for a,b in patches:
 expected=2 if a.startswith('Quantity.from_str') else 1
 assert s.count(a)==expected,(a,s.count(a));s=s.replace(a,b)
compile(s,'native_depth.py','exec');(R/'native_depth.py').write_bytes(s.encode())
panel=(P/'panel_p2f.json').read_bytes();assert sha(panel)=='a40ec956dff67a7280c176b0e392d522305d55e89b6a14e1eb543065647961bf'
q=json.loads(panel)[0];assert sha(canon(q['rows']))==q['case']['rows_sha'];assert sha(canon(q['case']['signals']))==q['case']['signal_sha']
p=[]
for arm in ['constant','changed']:
 depths=[3 if arm=='changed' and 9<=i<=14 else 2 for i in range(120)]
 c=dict(q['case'])
 if arm=='changed':c['case_id']=sha(canon({'source_case':c['case_id'],'depths':depths}))
 p.append({'arm':arm,'case':c,'rows':q['rows'],'depths':depths})
out=canon(p);(R/'panel.json').write_bytes(out)
print(json.dumps({'native_source_sha256':sha(s.encode()),'panel_sha256':sha(out),'patch_count':len(patches),'arms':[{'arm':x['arm'],'id':x['case']['case_id'],'depths_sha256':sha(canon(x['depths']))} for x in p]},sort_keys=True))
