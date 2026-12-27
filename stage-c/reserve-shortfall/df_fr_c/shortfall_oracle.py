# Explicit artificial units, independent of the profile calculations.
POSTINGS=((('origin','PAPER',-100),('wallet','PAPER',100)),
          (('wallet','PAPER',-50),('fee-sink','PAPER',50)))
BALANCES=({}, {('origin','PAPER'):-100,('wallet','PAPER'):100},
          {('origin','PAPER'):-100,('wallet','PAPER'):50,('fee-sink','PAPER'):50})
# cash, remaining, reserve, nominal available, shortfall, fee, cancel unknown, effects
STATES=((0,0,0,0,0,0,False,0),
        (100,0,0,100,0,0,False,1),
        (100,3,78,22,0,0,False,1),
        (50,3,78,-28,28,50,False,2),
        (50,3,78,-28,28,50,True,2),
        (50,3,78,-28,28,50,True,2),
        (50,2,52,-2,2,50,True,2),
        (50,1,26,24,0,50,True,2))
LINKS=(('S01','L01'),('S02',None),('S03','L02'),('S04',None),('S05',None),('S06',None),('S07',None))
STATUSES=('OPENED_FIXED','UNKNOWN_RESERVE_RETAINED','CONFIRMED_FEE_ACCOUNTED','CANCEL_UNCONFIRMED','RISK_REFUSED_SHORTFALL','CONFIRMED_PARTIAL_CANCEL','CONFIRMED_PARTIAL_CANCEL')
