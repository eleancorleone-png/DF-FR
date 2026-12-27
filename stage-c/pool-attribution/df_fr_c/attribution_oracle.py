"""Independent fixed artificial literal oracle, no risk or ledger imports."""
POSTINGS=(
 (('origin','PAPER',-1000),('wallet','PAPER',1000),('origin','COUPON',-6),('storage','COUPON',6)),
 (('storage','COUPON',-2),('wallet','COUPON',2),('wallet','PAPER',-51),('storage','PAPER',50),('fee-sink','PAPER',1)),
 (('storage','COUPON',-1),('wallet','COUPON',1),('wallet','PAPER',-26),('storage','PAPER',25),('fee-sink','PAPER',1)),
 (('wallet','PAPER',-2),('fee-sink','PAPER',2)),
)
BALANCES=(
 {},
 {('origin','PAPER'):-1000,('wallet','PAPER'):1000,('origin','COUPON'):-6,('storage','COUPON'):6},
 {('origin','PAPER'):-1000,('wallet','PAPER'):949,('storage','PAPER'):50,('fee-sink','PAPER'):1,('origin','COUPON'):-6,('storage','COUPON'):4,('wallet','COUPON'):2},
 {('origin','PAPER'):-1000,('wallet','PAPER'):923,('storage','PAPER'):75,('fee-sink','PAPER'):2,('origin','COUPON'):-6,('storage','COUPON'):3,('wallet','COUPON'):3},
 {('origin','PAPER'):-1000,('wallet','PAPER'):921,('storage','PAPER'):75,('fee-sink','PAPER'):4,('origin','COUPON'):-6,('storage','COUPON'):3,('wallet','COUPON'):3},
)
# cash, holding, reserve, available, fees, version, unknown external, ledger events
STATES=((0,0,0,0,0,None,False,0),(1000,0,0,1000,0,'A:v1',False,1),
 (1000,0,78,922,0,'A:v1',False,1),(949,2,26,923,1,'A:v1',False,2),
 (949,2,26,923,1,'A:v2',False,2),(949,2,78,871,1,'A:v2',False,2),
 (923,3,78,845,2,'A:v2',False,3),(923,3,78,845,2,'A:v2',False,3),
 (923,3,78,845,2,'A:v2',True,3),(921,3,78,843,4,'A:v2',True,4))
# per actor responsibility: holding, remaining, purchase principal, fee; reserve derived separately.
Z=(0,0,0,0)
RESP=(
 (Z,Z,Z,Z),(Z,Z,Z,Z),((0,3,0,0),Z,Z,Z),((2,1,50,1),Z,Z,Z),
 ((2,1,50,1),Z,Z,Z),((2,1,50,1),(0,2,0,0),Z,Z),
 ((2,1,50,1),(0,2,0,0),(1,0,25,1),Z),
 ((2,1,50,1),(0,2,0,0),(1,0,25,1),Z),
 ((2,1,50,1),(0,2,0,0),(1,0,25,1),Z),
 ((2,1,50,1),(0,2,0,0),(1,0,25,1),(0,0,0,2)),
)
STATUSES=('OPENING_LINKED','FIXED_V1_RESERVE','CONFIRMED_V1_PARTIAL','VERSION_ACTIVATION_NO_ECONOMIC_EFFECT',
 'FIXED_V2_RESERVE','CONFIRMED_OWNER_EXTERNAL_LINKED','REFUSED_ACCOUNT_AGGREGATE_RISK',
 'UNCONFIRMED_EXTERNAL_HOLD','CONFIRMED_UNATTRIBUTED_FEE_LINKED')
LINKS=(('A01','L01'),('A02',None),('A03','L02'),('A04',None),('A05',None),('A06','L03'),('A07',None),('A08',None),('A09','L04'))
