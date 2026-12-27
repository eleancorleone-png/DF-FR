import fs from 'node:fs/promises';import path from 'node:path';import vm from 'node:vm';import {execFileSync} from 'node:child_process';import {webcrypto} from 'node:crypto';import assert from 'node:assert/strict';import {readThroughReceiver,markReceiverUI} from './receiver_owner_bridge.mjs';
const root=path.dirname(new URL(import.meta.url).pathname),parent=path.dirname(root);
const src=await fs.readFile(path.join(parent,'stage-b-feedback-child-owner-projection-20261227/candidate/dist/server/index.js'),'utf8');
const actual=vm.runInNewContext(src.replace('export default {','const workerEntry={')+'\n({bcReadRoute,addBReadviewUI,addCReadviewUI,renderOriginal:()=>addLedgerUI(addMetricUI(addResearchUI(addOverviewUI(render(false)))))})',{Response,Request,URL,TextEncoder,crypto:webcrypto,console,Date,setTimeout});
const page=markReceiverUI(actual.addCReadviewUI(actual.addBReadviewUI(actual.renderOriginal())));
class E{constructor(){this.children=[];this.text='';this.value=''}set textContent(x){this.text=String(x);this.children=[]}get textContent(){return this.text+this.children.map(x=>x.textContent).join('')}append(...x){this.children.push(...x)}}
const nodes=Object.fromEntries(['state','time','rows','source','refresh'].map(k=>['b-readview-'+k,new E()]));nodes['b-readview-source'].value='feedback_child';
let wrong=null;
const fetch=async u=>{
 const r=await readThroughReceiver(new Request('https://local-projection-test.invalid'+u),'synthetic-internal-test-subject',{existingRoute:actual.bcReadRoute,readSyncView:async()=>JSON.parse(execFileSync('python',[path.join(root,'receiver_cli.py'),'view',path.join(root,'receiver-test.sqlite')],{encoding:'utf8'}))});
 if(!wrong)return r;const d=await r.json();d.receiver_sync[wrong]='f'.repeat(40);return Response.json(d);
};
const scripts=page.match(/<script>[\s\S]*?<\/script>/g);
vm.runInNewContext(scripts.at(-2).slice(8,-9),{document:{getElementById:k=>nodes[k],createElement:()=>new E()},fetch,Date});
for(let i=0;i<20&&!nodes['b-readview-state'].textContent.includes('非当前状态');i++)await new Promise(r=>setTimeout(r,10));
assert(nodes['b-readview-state'].textContent.includes('非当前状态'));
let refused=0;for(const k of ['archive_commit','archive_blob','content_sha256']){wrong=k;await nodes['b-readview-refresh'].onclick();assert(nodes['b-readview-state'].textContent.includes('UNKNOWN'));assert.equal(nodes['b-readview-rows'].children.length,0);refused++;}
console.log(JSON.stringify({status:'PASS_SCOPED_EXISTING_V7_RECEIVER_SOURCE_PINS',assertions:7,wrong_metadata_controls_refused:refused,actual_receiver_read_only:true}));
