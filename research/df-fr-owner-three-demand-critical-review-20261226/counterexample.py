from fractions import Fraction as F
import json,pathlib,hashlib
p=pathlib.Path(__file__).parent
f=json.loads((p/'toy-freeze.json').read_text());M=f['payoff'];s=f['start_strategy'];out=[]
for i in range(f['rounds']):
 m=min(range(3),key=lambda m:(M[s][m],m))
 new=max(range(3),key=lambda a:(M[a][m],-a))
 out.append({'round':i+1,'previous_strategy':s,'market':m,'new_strategy':new,'previous_payoff':M[s][m],'new_local_payoff':M[new][m],'fixed_panel_mean':str(F(sum(M[new]),3)),'fixed_panel_worst':min(M[new])})
 s=new
uniform=[str(sum(F(M[a][m],3) for a in range(3))) for m in range(3)]
assert all(x['new_local_payoff']==1 and x['fixed_panel_worst']==-1 for x in out)
assert uniform==['0','0','0']
print(json.dumps({'scope':'MATHEMATICAL_COUNTEREXAMPLE_ONLY','rounds':out,'local_mean':str(F(sum(x['new_local_payoff'] for x in out),len(out))),'independent_panel_worst_every_round':-1,'uniform_reference':uniform,'cash_reference':f['cash_payoff'],'no_market_data':True,'no_real_orders':True},sort_keys=True))
