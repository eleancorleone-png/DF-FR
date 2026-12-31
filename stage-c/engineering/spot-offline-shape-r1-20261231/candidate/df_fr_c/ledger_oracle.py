"""Independent literal posting and balance expectations for the four fixed mock facts."""
# Source: artificial arithmetic, not any market or account.
# Posting tuples are (account, unit, signed integral ticks).
POSTINGS=[
 [('origin','COUPON',-1000),('wallet','COUPON',1000),
  ('origin','PAPER',-2000),('wallet','PAPER',2000),
  ('origin','STAMP',-30000),('wallet','STAMP',30000)],
 [('wallet','COUPON',-250),('storage','COUPON',250),
  ('wallet','PAPER',-550),('storage','PAPER',550),
  ('wallet','STAMP',-1250),('fee-sink','STAMP',1250)],
 [('wallet','COUPON',250),('storage','COUPON',-250),
  ('wallet','PAPER',550),('storage','PAPER',-550),
  ('wallet','STAMP',1250),('fee-sink','STAMP',-1250)],
 [('wallet','COUPON',-200),('storage','COUPON',200),
  ('wallet','PAPER',-500),('storage','PAPER',500),
  ('wallet','STAMP',-1000),('fee-sink','STAMP',1000)],
]
OPEN={('origin','COUPON'):-1000,('origin','PAPER'):-2000,('origin','STAMP'):-30000,
      ('wallet','COUPON'):1000,('wallet','PAPER'):2000,('wallet','STAMP'):30000}
BALANCES=[
 {},
 OPEN,
 {('origin','COUPON'):-1000,('origin','PAPER'):-2000,('origin','STAMP'):-30000,
  ('wallet','COUPON'):750,('wallet','PAPER'):1450,('wallet','STAMP'):28750,
  ('storage','COUPON'):250,('storage','PAPER'):550,('fee-sink','STAMP'):1250},
 OPEN,
 {('origin','COUPON'):-1000,('origin','PAPER'):-2000,('origin','STAMP'):-30000,
  ('wallet','COUPON'):800,('wallet','PAPER'):1500,('wallet','STAMP'):29000,
  ('storage','COUPON'):200,('storage','PAPER'):500,('fee-sink','STAMP'):1000},
]
REVERSE_LINKS=[None,None,'L02',None]
