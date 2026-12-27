"""One fixed synthetic credential reader, no real qualification or dispatch."""
import argparse,hashlib,json
from pathlib import Path
from df_fr_runtime import match_fixture as F
CREDENTIAL_SHA="e2b81b603de94bbc30086abc2ebf07feeb89dd26f1eb515ecdb2ef18365edc33"
SOURCE_SHA="d2843efc33ae724878c4e6ff377dcbdafa5fef7c530c489f63b0b00df5166ac5"
def main():
    p=argparse.ArgumentParser();p.add_argument("database",type=Path);p.add_argument("epoch",type=int);p.add_argument("--context-json");a=p.parse_args()
    base={"status":"REFUSED_FIXTURE_ONLY","matched_fixture_count":0,"eligible_strategy_count":0,"esa_granted":False,"real_execution_authorized":False,"new_virtual_orders":0,"real_orders":0}
    try:
        q=Path(__file__).resolve().with_name("artificial-credential.json")
        if not q.is_file() or q.is_symlink():raise ValueError("CREDENTIAL_FILE")
        with q.open("rb") as f:b=f.read(16385)
        if len(b)>16384 or hashlib.sha256(b).hexdigest()!=CREDENTIAL_SHA:raise ValueError("CREDENTIAL_PIN")
        if hashlib.sha256(Path(F.__file__).read_bytes()).hexdigest()!=SOURCE_SHA:raise ValueError("FIXTURE_SOURCE_PIN")
        context=F.CONTEXT if a.context_json is None else json.loads(a.context_json)
        r=F.match(a.database,json.loads(b),context,a.epoch)
        r["fixed_credential_file_sha256"]=CREDENTIAL_SHA
        print(json.dumps(r,sort_keys=True,separators=(",",":")));return 0
    except (OSError,ValueError,TypeError,KeyError,RecursionError) as e:
        base["reason"]=str(e) if isinstance(e,ValueError) and str(e) in ("CREDENTIAL_FILE","CREDENTIAL_PIN","FIXTURE_SOURCE_PIN") else "FIXTURE_INPUT_REFUSED"
        print(json.dumps(base,sort_keys=True,separators=(",",":")));return 2
if __name__=="__main__":raise SystemExit(main())
