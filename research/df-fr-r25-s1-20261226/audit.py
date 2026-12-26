"""Independent vectorized rank oracle (no statsmodels import) for toy Gaussian null."""
import json,hashlib,pathlib
import numpy as np
from scipy.stats import norm
from math import fsum
P=pathlib.Path(__file__).parent
raw=(P/"result1.json").read_bytes()
d=json.loads(raw)
assert d["family_count"]==100 and set(d["full_family_rejections"].values())=={0}
assert d["positive_counts"]=={"holm":1,"fdr_bh":1,"fdr_by":0} and set(d["post_freeze_stronger_counts"].values())=={1}
assert d["exact_vector_checks"]==30 and len(d["negative"])==8
def sha(b):return hashlib.sha256(b).hexdigest()
rng=np.random.Generator(np.random.PCG64(20261226))
for arm,(m,rho) in zip(d["arms"],[(20,0.),(20,.9),(100,0.),(100,.9)],strict=True):
    p=norm.sf(np.sqrt(rho)*rng.standard_normal((1000,1))+np.sqrt(1-rho)*rng.standard_normal((1000,m)))
    assert sha(p.astype("<f8").tobytes())==arm["p_values_sha256"]
    s=np.sort(p,axis=1)
    # Any Holm rejection is equivalent to its first test crossing alpha/m.
    # Any BH/BY rejection requires some order statistic crossing its rank threshold.
    ix=np.arange(1,m+1,dtype=float)
    flags={"raw":(s[:,0]<=.05),"holm":(s[:,0]<=.05/m),
        "fdr_bh":np.any(s<=.05*ix/m,axis=1),
        "fdr_by":np.any(s<=.05*ix/m/fsum(1/i for i in range(1,m+1)),axis=1)}
    for k,v in flags.items():
        assert int(v.sum())==arm["counts_any_false_rejection"][k] and sha(np.packbits(v).tobytes())==arm["flags_sha256"][k]
assert d["formal_M9"]=="HOLD" and d["real_orders"]==d["real_requests"]==0
print(json.dumps({"status":"PASS_INDEPENDENT_VECTOR_RANK_ORACLE","families":4000,"method_family_checks":16000,"raw_sha256":sha(raw)},sort_keys=True))
