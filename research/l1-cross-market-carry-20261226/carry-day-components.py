"""Pure daily virtual hedge component calculation. No trade operations."""
from decimal import Decimal as D,getcontext
getcontext().prec=38
def calc(spot_open,spot_close,perp_open,perp_close,funding_after_entry):
    so,sc,po,pc=map(D,(spot_open,spot_close,perp_open,perp_close))
    assert min(so,sc,po,pc)>0 and len(funding_after_entry)==23
    q=D("0.5")/(so+po)
    basis=q*((po-so)-(pc-sc))
    direct=q*(sc-so)+q*(po-pc);assert abs(basis-direct)<D("1e-30")
    funding=q*sum((D(p)*D(r) for p,r in funding_after_entry),D(0))
    turnover=q*(so+po+sc+pc)
    gross=basis+funding
    return {"basis":str(basis),"funding":str(funding),"gross":str(gross),"net4_5bp":str(gross-D("0.00045")*turnover),"net10bp":str(gross-D("0.001")*turnover),"turnover":str(turnover)}
