from pathlib import Path
import pandas as pd,numpy as np
exec(Path('run.py').read_text().split('arms=')[0])
for root in ['pilot/','','unique/']:
 c=pd.read_csv(root+'candidates.csv')
 jobs=pd.read_csv(root+'jobs.csv')
 assert len(c)==48*len(jobs)
 assert c.groupby(['grammar','seed','arm']).grid_index.nunique().min()==48
 if root=='unique/':assert c.groupby(['grammar','seed','arm']).path.nunique().min()==48
 p=pd.read_csv(root+'paths.csv')
 table=c.set_index(['grammar','seed','arm','slot'])
 tops=jobs.set_index(['grammar','seed','arm']).top
 for i,row in p.iterrows():
    key=(row.grammar,row.seed,row.arm)
    v=table.loc[(*key,tops[key])]
    r,x,_=markets[row.market]
    w=weight(x,grid[int(v.grid_index)],int(v.type))
    h=np.abs(w-np.r_[0,w[:-1]])
    assert np.isclose(np.log(1+w*r-h*.0025).mean(),row.log,atol=1e-12,rtol=1e-8)
    assert np.isclose(w.mean(),row.exposure) and np.isclose(h.mean(),row.turnover)
    p.loc[i,'path']=digest(w)
 if '--fix' in sys.argv:p.to_csv(root+'paths.csv',index=False,float_format='%.10g')
 else:assert (p.path==pd.read_csv(root+'paths.csv').path).all()
 print(root,len(c),len(p),p.groupby('arm').path.nunique().to_dict())
