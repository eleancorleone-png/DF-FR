import json,hashlib,pathlib
p=pathlib.Path(__file__).parent
f=json.loads((p/'freeze.json').read_text()); r=json.loads((p/'result.json').read_text())
assert len(r['results'])==6
rows=orders=fills=0
for x in r['results']:
 n=p/f"result-{x['chunk']}-{x['arm']}.json"; ref=p/(x['arm']+'.json')
 assert n.read_bytes()==ref.read_bytes()
 assert hashlib.sha256(n.read_bytes()).hexdigest()==x['sha256']==f['pins'][ref.name]
 a=json.loads(n.read_bytes())['rows']
 assert len(a['rows'])==120 and len(a['reveals'])==120 and not a['errors'] and a['open_orders']==0
 rows+=len(a['rows']);orders+=len(a['orders']);fills+=len(a['fills'])
 if x['arm']=='cash':assert len(a['orders'])==len(a['fills'])==0
assert (rows,orders,fills)==(720,236,102)
print(json.dumps({'pass':True,'cases':6,'rows':rows,'orders':orders,'fills':fills,'source':'fixed I2-B original native byte outputs; separate read-only verification'},sort_keys=True))
