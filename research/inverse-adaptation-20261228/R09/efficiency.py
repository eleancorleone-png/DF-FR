import pandas as pd,numpy as np
c=pd.read_csv('unique/candidates.csv')
p=pd.read_csv('unique/paths.csv')
j=pd.read_csv('unique/jobs.csv')
d=pd.read_csv('unique/progress.csv')
rows=[]
for a,g in c.groupby('arm'):
 t=j[j.arm==a].cpu_seconds.sum()
 u=d[d.arm==a]
 q=p[p.arm==a]
 for k,h in q.groupby('market'):
    # descriptive positive historical log paths, no formal acceptance
    n=h[h.log>0].path.nunique()
    rows.append([a,k,len(g),g.path.nunique(),t,int((u.second>u['first']).sum()),h.path.nunique(),n,n/t])
pd.DataFrame(rows,columns='arm market slots unique_dev cpu improved_24 distinct_winners positive_unique per_search_cpu_second'.split()).to_csv('efficiency.csv',index=False)
