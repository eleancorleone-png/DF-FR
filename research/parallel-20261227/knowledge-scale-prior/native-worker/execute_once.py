"""One authorized fixed experiment through installed worker only."""
import json
from pathlib import Path
import subprocess
import time

HERE=Path(__file__).resolve().parent
DB=HERE/"knowledge-scale-experiment.sqlite"
LOG=HERE/"knowledge-scale-execution-commands.jsonl"
CLI=HERE/"venv/bin/df-fr"
PIN_ARGS=("KNOWLEDGE_PRIOR_SCALE","923f2bc5d0e509676d94e6879d5ecfda74a578ca34fcdda7904b5cf83bdb9026",
 "6c8bd469cb9544a4fd945cefea964b4b0439a1c8523f35475db0f954f0c47b17","2026122704",
 "numpy-seedsequence-v1","knowledge-prior-scale-budget-v1","c0e90801356482388d30edb110635386bf85f9a1f0d98f01abe9c043f2f6e89e")
if DB.exists() or LOG.exists():raise RuntimeError("EXISTING_FIXED_EXECUTION_DO_NOT_RERUN")
with LOG.open("x") as log:
    def call(label,*args,expected=0):
        t=time.perf_counter();p=subprocess.run([str(CLI),*map(str,args)],capture_output=True,text=True)
        row={"label":label,"args":[str(a) if a!=DB else DB.name for a in args],"exit":p.returncode,
             "wall_seconds":time.perf_counter()-t}
        try:row["output"]=json.loads(p.stdout if p.returncode==0 else p.stderr)
        except (ValueError,TypeError):row["output"]="NON_JSON_OUTPUT_RETAINED_AS_STATUS_ONLY"
        log.write(json.dumps(row,sort_keys=True)+"\n");log.flush()
        if p.returncode!=expected:raise RuntimeError("CLI_EXIT_MISMATCH_"+label)
        return row["output"]
    call("init","task-init",DB)
    call("worker-init","worker-init",DB)
    bad=list(PIN_ARGS);bad[3]="2026122705"
    assert call("wrong-seed-refusal","research-experiment-submit",DB,*bad,expected=2)["reason"]=="FIXED_RESEARCH_PROTOCOL_NOT_APPROVED"
    good=call("admit","research-experiment-submit",DB,*PIN_ARGS)
    assert good["status"]=="ADMITTED" and good["state"]=="PENDING"
    key=good["task_key"]
    assert call("direct-run-refusal","task-run",DB,key,expected=2)["reason"]=="RESEARCH_EXPERIMENT_WORKER_REQUIRED"
    # This is the only actual main-experiment execution path.
    result=call("one-worker-experiment","worker-batch",DB,"knowledge-scale-fixed","--max-tasks",1)
    assert result["attempted"]==1 and len(result["outcomes"])==1 and result["outcomes"][0]["status"]=="COMMITTED"
    replay=call("empty-batch-replay","worker-batch",DB,"knowledge-scale-fixed","--max-tasks",1)
    assert replay["attempted"]==0
    again=call("duplicate-admission","research-experiment-submit",DB,*PIN_ARGS)
    assert again["status"]=="ALREADY_ADMITTED" and again["state"]=="COMPLETED"
    print(json.dumps({"task_key":key,"result_sha256":result["outcomes"][0]["result_sha256"],"worker_once":"COMMITTED","repeat_attempted":0}))
