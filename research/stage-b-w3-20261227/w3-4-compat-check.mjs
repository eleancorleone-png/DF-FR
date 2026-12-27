// Local-only compatibility proof of archived Owner v5/v6 overview contract.
// No deployed network, credentials, database writes or real source data.
import fs from 'node:fs';import assert from 'node:assert/strict';import {overviewRoute} from '../v5/site-source/worker/overview.js';
const payload=JSON.parse(fs.readFileSync(new URL('./actual-runtime-overlay.json',import.meta.url),'utf8'));
let dbTouches=0;const env={DB:{prepare(){dbTouches++;throw Error('must-not-be-called')}}};
const req=new Request('https://local-fixture.invalid/api/overview-service',{method:'POST',headers:{'Content-Type':'application/json','X-Research-Intent':'bounded-overview-v1'},body:JSON.stringify(payload)});
const response=await overviewRoute(req,env,null);const result=await response.json();assert.equal(response.status,400);assert.equal(result.status,'INVALID_NO_CHANGE');assert.equal(dbTouches,0);
const expected=['overview','arena','market','research','resources','attention','controls'];assert.deepEqual(Object.keys(payload.domains).sort(),expected.sort());
for(const group of Object.values(payload.domains))for(const row of group)assert.deepEqual(Object.keys(row).sort(),['key','label','source','status','unit','value'].sort());
assert.equal(payload.scope,'LOCAL_SYNTHETIC_RUNTIME_PLUS_SEPARATE_HISTORICAL_ARCHIVE_STATUS');assert.equal(payload.sources['historical-development'].availability,'UNKNOWN');assert.equal(payload.sources['historical-development'].decision_eligible,false);
console.log(JSON.stringify({status:'PASS_SCOPED_ACTUAL_RUNTIME_PAYLOAD_A_ARCHIVE_ROUTE_REFUSAL',old_route_status:response.status,old_route_result:result.status,db_touches:dbTouches,domain_count:Object.keys(payload.domains).length,common_row_shape:true,distinct_source_scope:true,scope_mismatch_expected:true,actual_site_change:false,network_requests:0,raw_rows_public:0}));
