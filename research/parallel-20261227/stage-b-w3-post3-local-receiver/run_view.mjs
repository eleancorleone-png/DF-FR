import {readLocalFixture} from './post3_fixture_view.mjs';
import {execFileSync} from 'node:child_process';
const db=process.argv[2],disconnect=process.argv.includes('--disconnect');
const v=await readLocalFixture(()=>JSON.parse(execFileSync('python',['-B','post3_receiver_cli.py','view',db,...(disconnect?['--disconnect']:[])],{encoding:'utf8'})));
const x=await v.json();
if(x.status==='OBSERVED_SCOPED'){
 if(Object.keys(x.domains).length!==7||x.details.length!==1||x.details[0].receipt_status!=='VERIFIED_LOCAL_RECEIPT'||x.details[0].result_sha256!=='5624b9fd04ef759bc5185e166c8e52985938dd43fa4c8253b480c77dfc80e63c'||x.real_orders!==0||x.esa_granted!==false||x.sources['ura-reference'].read_at!==x.receiver_sync.source_times['ura-reference'])throw Error('VIEW_MISMATCH');
}
console.log(JSON.stringify(x));
