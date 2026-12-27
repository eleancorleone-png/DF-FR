"""Additive read-only check for one persisted SR02-derived engineering result.

The frozen family verifier and identity are unchanged. This checks two additional
internal invariants from recorded rows, not the DGP, provenance, or finances.
"""
import argparse
import hashlib
import json
import re
from pathlib import Path

EXPECTED_FILE_SHA256 = "755a888600a95e26cb700f6f798d05734f02ea07f5758165ad496e51166e6ae2"
EXPECTED_RESULT_SHA256 = "8acafa050ee84cc7711c48d38f8c9566035b30cd182fc3e3d799f378ff69efc7"
ORIGINS = (0,3,2)
ARMS = ("knowledge","neutral")
def require(ok,reason):
    if not ok:raise ValueError(reason)
def canonical(x):return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def digest(x):return hashlib.sha256(canonical(x)).hexdigest()
def valid_sha(s):return type(s) is str and re.fullmatch("[0-9a-f]{64}",s) is not None
def verify_panel_consistency(r):
    """Assumes previously verified finite result; independently validates panel-specific rows."""
    proposals={}
    for step in r["steps"]:
        for row in step["proposals"]:
            k=(row["origin_step"],row["arm"])
            require(k not in proposals,"DUPLICATE_PROPOSAL")
            proposals[k]=row
    feedback={}
    for row in r["feedback"]:
        if row["status"]!="MATURED_EVALUATED":continue
        k=(row["origin_step"],row["arm"])
        require(k not in feedback,"DUPLICATE_MATURE_FEEDBACK")
        feedback[k]=row
    require(set(feedback)=={(t,a) for t in ORIGINS for a in ARMS},"MATURE_FEEDBACK_COVERAGE")
    panels=set()
    checks=[]
    for origin in ORIGINS:
        shared_panel=None
        maps=[]
        for arm in ARMS:
            f=feedback[origin,arm];p=proposals[origin,arm]
            require(f["proposal_sha256"]==p["proposal_sha256"],"PROPOSAL_BINDING")
            ids=p["ids"];errs=f["dev_errors"]
            require(type(ids) is list and len(ids)==6 and len(set(ids))==6 and
                    all(type(i) is int and 0<=i<36 for i in ids),"CANDIDATE_IDS")
            require(type(errs) is list and len(errs)==6 and
                    all(type(e) is int and 0<=e<=72 for e in errs),"CANDIDATE_ERRORS")
            panel=f["source_panel_sha256"]
            require(valid_sha(panel),"PANEL_DIGEST_FORMAT")
            if shared_panel is None:shared_panel=panel
            else:require(shared_panel==panel,"PAIRED_PANEL_MISMATCH")
            maps.append(dict(zip(ids,errs)))
        require(shared_panel not in panels,"DISTINCT_ORIGIN_PANEL_MISMATCH")
        panels.add(shared_panel)
        overlap=set(maps[0])&set(maps[1])
        require(all(maps[0][i]==maps[1][i] for i in overlap),"SHARED_CANDIDATE_ERROR_MISMATCH")
        checks.append({"origin":origin,"same_panel_per_arm":True,"shared_candidate_count":len(overlap),
                       "shared_candidate_errors_equal":True})
    return {"status":"PASS_SCOPED_ADDITIONAL_PANEL_CONSISTENCY","mature_origins":len(ORIGINS),
            "distinct_panel_digests":len(panels),"shared_candidate_comparisons":sum(x["shared_candidate_count"] for x in checks),
            "origin_checks":checks,"dgp_reexecuted":False,"financial_inference":False}

def main():
    parser=argparse.ArgumentParser();parser.add_argument("result",type=Path);args=parser.parse_args()
    raw=args.result.read_bytes()
    require(hashlib.sha256(raw).hexdigest()==EXPECTED_FILE_SHA256,"PERSISTED_FILE_PIN_MISMATCH")
    result=json.loads(raw)
    require(digest(result)==EXPECTED_RESULT_SHA256,"CANONICAL_RESULT_PIN_MISMATCH")
    out=verify_panel_consistency(result)
    out["persisted_file_sha256"]=EXPECTED_FILE_SHA256
    out["canonical_result_sha256"]=EXPECTED_RESULT_SHA256
    print(json.dumps(out,indent=2))
if __name__=="__main__":main()
