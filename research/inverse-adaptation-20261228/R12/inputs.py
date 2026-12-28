import json,hashlib,base64,subprocess
from pathlib import Path
import pandas as pd,numpy as np
def load_prices(fetch=False):
    data={}
    for k,s in json.load(open('sources.json')).items():
        path=Path('../'+k+'.csv')
        if fetch:
            blob=json.loads(subprocess.check_output(['gh','api','repos/'+s['repo']+'/git/blobs/'+s['blob']]))
            path.write_bytes(base64.b64decode(blob['content']))
        b=path.read_bytes()
        assert hashlib.sha1(b'blob %d\0'%len(b)+b).hexdigest()==s['blob']
        d=pd.read_csv(path)
        d['month']=d.iloc[:,0].str.slice(0,7)
        d=d[d.month.between('1999-01','2025-12')]
        if k=='fxm':
            q=d.pivot(index='month',columns='Country',values='Exchange rate')
            for key,col in zip('EUR GBP CAD JPY CHF AUD NZD SEK NOK'.split(),['Euro','United Kingdom','Canada','Japan','Switzerland','Australia','New Zealand','Sweden','Norway']):
                data[key]=1/q[col]
        else:data[k.upper()]=d.set_index('month').Price
    idx=pd.period_range('1999-01','2025-12',freq='M').astype(str)
    for k,v in data.items():
        assert v.index.equals(idx) and np.isfinite(v).all() and (v>0).all(),k
    return pd.DataFrame(data)
if __name__=='__main__':
    import sys
    print(load_prices('--fetch' in sys.argv).count())
