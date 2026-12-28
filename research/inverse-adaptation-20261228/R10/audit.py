import pandas as pd,numpy as np
r=pd.read_csv('metrics.csv')
s=pd.read_csv('evaluations.csv')
old=pd.read_csv('../R09/unique/paths.csv')
match=r.merge(old,left_on=['grammar','seed','market','method'],right_on=['grammar','seed','market','arm'],suffixes=('','_old'))
assert len(match)==240 and (match.path==match.path_old).all()
assert np.allclose(match.log,match.log_old,atol=1e-11,rtol=0)
assert len(s)==3072 and len(r)==1248
for (_,_,label),z in s.groupby(['grammar','seed','method']):
 assert z.path.nunique()==len(z)==(24 if label in ('Mimic','Shift') else 48)
teams=s[(s.left>=0)&(s.slot<12)]
assert teams.groupby(['grammar','seed','slot']).path.nunique().eq(1).all()
rows=[]
for k,f in r.groupby('market'):
 a=f.groupby('method').mean(numeric_only=True)
 y=a.log
 inc=y.Late-y.C
 form=.5*((y.Switch-y.Late)+(y.D-y.OldD))
 search=.5*((y.OldD-y.Late)+(y.D-y.Switch))
 assert abs(inc+form+search-y.D+y.C)<1e-12
 rows.append([k,inc,form,search,y.D-y.C,1-a.mse.Mimic/a.mse.D,y.Mimic-y.D,a.gross.Mimic-a.gross.D,a.fee50.Mimic-a.fee50.D])
pd.DataFrame(rows,columns='market eligibility form proposal total mse_reduction mimic_delta gross_delta fee50_delta'.split()).to_csv('diagnosis.csv',index=False,float_format='%.12g')
print('PASS: 240 inherited paths, 3072 evaluations, 1248 market rows, common initial teams, symmetric identities')
