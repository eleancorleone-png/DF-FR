"""Optional authenticated GitHub REST for the private source repo via gh CLI."""
import subprocess,json,base64,hashlib,csv,io,pathlib
def monthly(b):
    d={}
    for row in csv.DictReader(io.StringIO(b.decode('utf-8-sig'))):
        t=row['time'][:7]
        if '2016'<=t<'2026' and float(row['PriceUSD'] or 0)>0:d[t]=float(row['PriceUSD'])
    assert len(d)==120
    return d
if __name__=='__main__':
    cm=[]
    for k,v in json.load(open('inputs.json')).items():
        url='repos/'+v['repo']+('/git/blobs/'+v['sha'] if 'sha' in v else '/contents/'+v['p']+'?ref='+v['ref'])
        b=base64.b64decode(json.loads(subprocess.check_output(['gh','api',url]))['content'])
        if 'sha' in v:assert hashlib.sha1(b'blob %d\0'%len(b)+b).hexdigest()==v['sha']
        if k in ['btc','eth','ltc']:cm.append(monthly(b))
        else:pathlib.Path('../'+k+('.csv' if k in ['sp','macro'] else '.json')).write_bytes(b)
    pathlib.Path('../cm.json').write_text(json.dumps(cm))
