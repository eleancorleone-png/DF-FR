"""Independent literal synthetic exact effects, specified before execution.
COUPON ticks .001, PAPER ticks .01; STAMP unused. No market economics.
"""
POSTINGS=(
 (('origin','PAPER',-1000),('wallet','PAPER',1000),
  ('origin','COUPON',-6),('storage','COUPON',6)),
 (('storage','COUPON',-2),('wallet','COUPON',2),
  ('wallet','PAPER',-51),('storage','PAPER',50),('fee-sink','PAPER',1)),
)
BALANCES=(
 {},
 {('origin','PAPER'):-1000,('wallet','PAPER'):1000,
  ('origin','COUPON'):-6,('storage','COUPON'):6},
 {('origin','PAPER'):-1000,('wallet','PAPER'):949,('storage','PAPER'):50,
  ('fee-sink','PAPER'):1,('origin','COUPON'):-6,('storage','COUPON'):4,('wallet','COUPON'):2},
)
REVERSE_LINKS=(None,None)
# Independent literal source-prefix states, not computed from risk or posting code:
# (wallet PAPER, wallet COUPON, remaining intent, reserve PAPER, ledger events)
STATES=((0,0,0,0,0),(1000,0,0,0,1),(1000,0,3,78,1),
        (1000,0,3,78,1),(949,2,1,26,2),(949,2,0,0,2))
STATUSES=('OPENING_LINKED','ACCEPTED_MOCK','REFUSED_FIXTURE_EXPOSURE',
          'CONFIRMED_FIXED_PARTIAL_LINKED','CONFIRMED_FIXED_CANCEL_NO_EFFECT')
LINKS=(('S01','L01'),('S02',None),('S03',None),('S04','L02'),('S05',None))
