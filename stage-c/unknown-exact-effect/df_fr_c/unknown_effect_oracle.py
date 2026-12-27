"""Literal independent fixed artificial test oracle. No imports or executable risk logic."""
POSTINGS=(
 (('origin','PAPER',-1000),('wallet','PAPER',1000),('origin','COUPON',-6),('storage','COUPON',6)),
 (('storage','COUPON',-2),('wallet','COUPON',2),('wallet','PAPER',-51),('storage','PAPER',50),('fee-sink','PAPER',1)),
)
BALANCES=({}, {('origin','PAPER'):-1000,('wallet','PAPER'):1000,('origin','COUPON'):-6,('storage','COUPON'):6},
 {('origin','PAPER'):-1000,('wallet','PAPER'):949,('storage','PAPER'):50,('fee-sink','PAPER'):1,('origin','COUPON'):-6,('storage','COUPON'):4,('wallet','COUPON'):2})
# cash, holding, outstanding, reserve, phase, ledger events
STATES=((0,0,0,0,'EMPTY',0),(1000,0,0,0,'OPENING',1),(1000,0,3,78,'UNKNOWN',1),
        (1000,0,3,78,'UNKNOWN_CANCEL',1),(1000,0,3,78,'UNKNOWN_CANCEL',1),
        (949,2,1,26,'PARTIAL_UNKNOWN_REMAINDER',2),(949,2,1,26,'PARTIAL_UNKNOWN_REMAINDER',2),
        (949,2,0,0,'CONFIRMED_CANCELLED_REMAINDER',2))
STATUSES=('OPENING_LINKED','UNKNOWN_INTENT_RECORDED','CANCEL_ACK_UNKNOWN','REFUSED_NEW_RISK_UNKNOWN',
          'CONFIRMED_LATE_PARTIAL_LINKED','REFUSED_NEW_RISK_UNKNOWN','CONFIRMED_CANCEL_NO_EFFECT')
LINKS=(('Q01','L01'),('Q02',None),('Q03',None),('Q04',None),('Q05','L02'),('Q06',None),('Q07',None))
