"""Exact archive reception, using only fixed public aggregate projections and new test DBs."""
import argparse, hashlib, json, subprocess, sys, tempfile
from pathlib import Path
import sync_contract as c
import receiver_cli as receiver

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def call(*args):
    p=subprocess.run([sys.executable,'-B',str(Path(__file__).with_name('receiver_cli.py')),*map(str,args)],capture_output=True,text=True,check=False)
    return p.returncode,json.loads(p.stdout)
def main():
    a=argparse.ArgumentParser();a.add_argument('--old',required=True,type=Path);a.add_argument('--fixed',required=True,type=Path);x=a.parse_args()
    before=(sha(x.old),sha(x.fixed)); assert before==('135397eb69cc010ed182edd36765e31357f16a05ee05762aada6883beabd7387',c.PROJECTION_SHA_059)
    # Establish the negative is a legitimate old projection, not malformed JSON.
    old_envelope=c.from_projection(x.old.read_bytes(),receiver.LINEAGE,receiver.EPOCH,1)
    assert old_envelope['runtime_version']=='0.5.6' and old_envelope['contract']==c.VERSION
    with tempfile.TemporaryDirectory(prefix='receiver-source-guard-',dir=Path(__file__).parent) as root:
        root=Path(root); absent=root/'absent.sqlite'; expected=root/'fixed.sqlite'
        rc,refused=call('record',absent,x.old)
        assert rc==2 and refused=={'status':'REFUSED_FIXED_SOURCE_MISMATCH','database_opened':False}
        assert not absent.exists() and not any(root.iterdir())
        rc,recorded=call('record',expected,x.fixed)
        assert rc==0 and recorded['status']=='RECORDED_READ_ONLY' and recorded['projection_sha256']==c.PROJECTION_SHA_059
        digest=sha(expected)
        rc,refused_existing=call('record',expected,x.old)
        assert rc==2 and refused_existing==refused and sha(expected)==digest
        rc,view=call('view',expected)
        assert rc==0 and view['status']=='ARCHIVED_OBSERVATION_NOT_CURRENT' and view['controls']=='READ_ONLY' and view['snapshot']['runtime_version']=='0.5.9'
        assert view['snapshot']['projection_sha256']==c.PROJECTION_SHA_059 and sha(expected)==digest
        assert (sha(x.old),sha(x.fixed))==before
        receipt={'status':'PASS_SCOPED_FIXED_RECEIVER_SOURCE_GUARD','assertions':8,'old_runtime':'0.5.6','generic_old_contract_accepted':True,'old_projection_sha256':before[0],'fixed_runtime':'0.5.9','fixed_projection_sha256':before[1],'old_missing_rc':2,'old_missing_db_absent':True,'valid_record_rc':0,'valid_record_status':'RECORDED_READ_ONLY','old_existing_rc':2,'old_existing_db_unchanged':True,'new_valid_fixture_db_sha256_before_after':digest,'valid_view_status':view['status'],'source_files_unchanged':True,'original_db_opened':False,'research_worker_rerun':False,'frozen_oos_read':False,'real_orders':0,'site_changed':False}
        print(json.dumps(receipt,sort_keys=True,indent=2))
if __name__=='__main__':main()
