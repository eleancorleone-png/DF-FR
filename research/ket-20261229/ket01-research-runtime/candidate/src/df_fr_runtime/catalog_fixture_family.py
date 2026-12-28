"""Finite integer engineering-contract family, NOT scientific research or strategy."""
def calculate(values):
    return {"count":len(values),"sum":sum(values),"min":min(values),"max":max(values),
            "all_nonnegative":all(x>=0 for x in values),"scientific_result":False,"search_attempts":0}

def independent_check(values,result):
    # Read-only oracle: integer loop, no call to calculate or scientific computation.
    total=0;count=0;low=high=values[0];nonneg=True
    for n in values:
        count+=1;total+=n
        if n<low:low=n
        if n>high:high=n
        if n<0:nonneg=False
    return type(result) is dict and all(type(result.get(k)) is int for k in ("count","sum","min","max","search_attempts")) and all(type(result.get(k)) is bool for k in ("all_nonnegative","scientific_result")) and result=={"count":count,"sum":total,"min":low,"max":high,
            "all_nonnegative":nonneg,"scientific_result":False,"search_attempts":0}
