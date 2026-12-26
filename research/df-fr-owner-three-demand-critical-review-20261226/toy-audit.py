import json
r=json.load(open('toy-result.json'));f=json.load(open('toy-freeze.json'))
assert len(r['rounds'])==30
for i,x in enumerate(r['rounds']):
 assert x['previous_strategy']==i%3 and x['market']==(i+2)%3 and x['new_strategy']==(i+1)%3
 assert x['previous_payoff']==-1 and x['new_local_payoff']==1 and x['fixed_panel_mean']=='0' and x['fixed_panel_worst']==-1
M=f['payoff'];assert [sum(row) for row in M]==[0,0,0]
assert [sum(row[m] for row in M) for m in range(3)]==[0,0,0]
print(json.dumps({'status':'PASS','derived_three_round_cycle_repeats':10,'current_opponent_local_payoff':1,'all_market_worst':-1,'fixed_uniform_worst':0,'cash_worst':0,'scope':'toy game, no new financial evidence'},sort_keys=True))
