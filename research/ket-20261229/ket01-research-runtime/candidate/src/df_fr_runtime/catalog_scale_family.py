"""Finite engineering calculation using the previously frozen scale-prior primitives.

Does not call the original full run_experiment or alter its globals. Synthetic
only, small frozen profile, no confidence intervals, qualification, strategy,
market data, account, external I/O or network.
"""
import math
import numpy as np

def calculate(profile):
    from . import knowledge_scale_prior as prior
    if np.__version__!="2.3.5" or (prior.T,prior.B,len(prior.CANDIDATES))!=(256,12,64):
        raise ValueError("FIXED_SCALE_FAMILY_DEPENDENCY")
    n=profile["parameters"]["replicas_per_world"];seed=profile["seed"]
    rows=[];seeds=np.random.SeedSequence(seed).spawn(3*n)
    for wi,world in enumerate(prior.WORLDS):
        for i in range(n):
            pseed,dseed,tseed,sseed=seeds[wi*n+i].spawn(4)
            rng=np.random.default_rng(pseed)
            plant=(1 if world=="MISMATCH_ABSOLUTE" else 0,int(rng.integers(4)),
                   float(rng.choice([-.6,-.4,.4,.6])),int(rng.choice([-1,1])))
            dev=prior._data(dseed,world,plant,False)
            test=prior._data(tseed,world,plant,True)
            srng=np.random.default_rng(sseed);priorities=-np.log(np.maximum(srng.random(64),np.finfo(float).tiny))
            arms={}
            for arm in prior.ARMS:
                cid,ids,errors=prior._search(arm,priorities,dev)
                if cid<0:te=-1;pos=tp=0
                else:
                    signal=prior._signal(test[0],prior.CANDIDATES[cid])
                    te=int(np.count_nonzero(signal!=test[1]));pos=int(np.count_nonzero(signal))
                    tp=int(np.count_nonzero(signal & (test[1]==1)))
                agree=bool(cid>=0 and world!="NULL" and
                    (prior.CANDIDATES[cid][0],prior.CANDIDATES[cid][1],prior.CANDIDATES[cid][3])==(plant[0],plant[1],plant[3]))
                arms[arm]=[ids,errors,cid,te,pos,tp,agree]
            rows.append({"world":world,"replica":i,"plant":list(plant) if world!="NULL" else None,"arms":arms})
    aggregate={}
    for world in prior.WORLDS:
        group=[r for r in rows if r["world"]==world]
        aggregate[world]={}
        for arm in prior.ARMS:
            m=[prior.row_metrics(r["arms"][arm]) for r in group]
            aggregate[world][arm]={k:float(math.fsum(v[k] for v in m)/n) for k in m[0]}
    return {"status":"SCOPED_SYNTHETIC_SCALE_PRIOR_ENGINEERING_CHECK","seed":seed,"replicas_per_world":n,
       "arm_row_fields":list(prior.ARM_FIELDS),"replicas":rows,"world_arm_means":aggregate,
       "resource_counters":{"candidate_scoring_calls":3*n*3*12,"dev_rows_scored_candidates":3*n*3*12*256,
          "heldout_selected_forecast_rows":3*n*3*256,"unique_generated_dev_test_rows":3*n*2*256,"priority_keys_per_replica":64},
       "scientific_result":False,"financial_inference":False,"joint_scientific_criterion":"NOT_EVALUATED_ENGINEERING_ONLY",
       "real_market_data":False,"real_orders":0,"esa_granted":False,"no_frozen_oos_read":True}
