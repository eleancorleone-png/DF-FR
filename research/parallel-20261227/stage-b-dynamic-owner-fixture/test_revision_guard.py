"""Targeted receiver guard; clock here is an explicit synthetic negative control."""
from pathlib import Path
import hashlib,json,sqlite3,sys,subprocess
import sync_contract as c
raw,receiver,cli=map(Path,sys.argv[1:4])
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
before=sha(receiver)
e=c.from_local_fixture_projection(raw.read_bytes(),c.LOCAL_LINEAGE,1,1)
assert len(e['content']['task_history'])==2
with sqlite3.connect(':memory:') as db:
 c.initialize(db,c.LOCAL_LINEAGE,1,'LOCAL_FIXTURE_ONLY')
 # Explicit boundary test of an invalid initial revision, not an actual current observation.
 result=c.put(db,e,c.stamp(e['source_read_at'])+1)
 assert result=='SOURCE_REVISION_MISMATCH_NO_CHANGE' and db.execute('SELECT count(*) FROM display_snapshots').fetchone()==(0,)
actual=json.loads(subprocess.check_output(['python',str(cli),'view',str(receiver)],text=True))
assert actual['status']=='UNKNOWN' and actual['reason']=='EXPIRED' and actual['snapshot'] is None and sha(receiver)==before
print(json.dumps({'status':'PASS_SCOPED_LOCAL_REVISION_CARDINALITY_GUARD','synthetic_boundary_control':'SOURCE_REVISION_MISMATCH_NO_CHANGE','no_invalid_row_recorded':True,'actual_existing_receiver_expired':True,'existing_receiver_unchanged':True,'no_producer_rerun':True},sort_keys=True))
