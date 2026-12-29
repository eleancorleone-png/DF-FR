// Reproducible Node.js version of executed V8 read-side check (328 checks).
// No model, market source, historical re-scoring, private file or network access.
// This saved version adds a Git blob pin and file input; it was NOT rerun.
import fs from "node:fs";
import crypto from "node:crypto";
const input=fs.readFileSync(process.argv[2]);
const blob=crypto.createHash("sha1").update(Buffer.concat([Buffer.from("blob "+input.length+"\0"),input])).digest("hex");
if(blob!=="36f0b24edb743304a4e5dc6600c493405f06ec74") throw Error("fixed public source blob");
const j=JSON.parse(input);
const W={KNOWLEDGE:[1n,2n,4n,8n],UNIFORM:[1n,1n,1n,1n],REVERSE_PRIOR:[8n,4n,2n,1n]};
const Q=(a,b=1n)=>{let x=a,y=b;while(y!==0n){[x,y]=[y,x%y]};return[a/x,b/x]};
const add=([a,b],[c,d])=>Q(a*d+b*c,b*d);
const mul=([a,b],[c,d])=>Q(a*c,b*d);
const repr=([a,b])=>b===1n?`${a}`:`${a}/${b}`;
const parse=s=>{let [a,b="1"]=s.split("/");return Q(BigInt(a),BigInt(b))};
let n=0;const check=(ok,why)=>{if(!ok)throw Error(why);n++};let out={};
for(const d of ["1","4"]){
 const lock=j.training_lock_summary[d];const distribution={};
 check(lock.slates.length===6,"slate count");
 check(new Set(lock.slates.map(s=>s.slate.join(","))).size===6,"slate distinct");
 for(const [mode,wt] of Object.entries(W)){
  let mass=Q(0n);const picked={0:Q(0n),1:Q(0n),2:Q(0n),3:Q(0n),4:Q(0n)};
  const offers={1:Q(0n),2:Q(0n),3:Q(0n),4:Q(0n)};
  for(const e of lock.slates){
   let [a,b]=e.slate;check(1<=a&&a<b&&b<=4,"slate ids");
   const w=wt.reduce((x,y)=>x+y,0n),x=wt[a-1],y=wt[b-1];
   const p=add(mul(Q(x,w),Q(y,w-x)),mul(Q(y,w),Q(x,w-y)));
   check(repr(p)===repr(parse(e.prob[mode])),"probability");
   mass=add(mass,p);offers[a]=add(offers[a],p);offers[b]=add(offers[b],p);
   check([0,a,b].includes(e.winner),"winner offered");
   const selected=[a,b].sort((i,j)=>lock.train_net_log[String(j)]-lock.train_net_log[String(i)]||i-j)[0];
   const expected=lock.train_net_log[String(selected)]>lock.train_net_log["0"]?selected:0;
   check(expected===e.winner,"frozen training winner");
   picked[e.winner]=add(picked[e.winner],p);
  }
  check(repr(mass)==="1","mass");
  check(repr(Object.values(offers).reduce(add,Q(0n)))==="2","two distinct offers");
  for(const cost of ["0","0.001","0.0025","0.005"]){
   const dg=j.budget_opportunity_diagnostics[`${d}:${mode}:${cost}`];
   for(const [o,p] of Object.entries(picked))check(repr(p)===repr(parse(dg.selection_distribution[o])),"selection mass")
  }
  distribution[mode]={offerSlots:2,slates:6,distinctCandidateCoverage:4,offerMassSum:repr(Object.values(offers).reduce(add,Q(0n))),selectionMassSum:repr(Object.values(picked).reduce(add,Q(0n))),differentOfferLawFromUniform:mode==="UNIFORM"?false: true};
 }
 for(const o of [0,1,2,3,4,5])for(const c of ["0","0.001","0.0025","0.005"]){
  let z=j.candidate_cost_metrics[`${d}:${o}:${c}`];check(z&&Object.keys(z).length===7,"aggregate coverage");
 }
 out[d]={eligibleOfferCandidates:4,baselineComparators:2,law:distribution,publicEvaluatedPathCoverage:24};
}
console.log(JSON.stringify({checks:n,out,trainPathsInArchivedReceipt:12,realHistoricalScoresRecomputed:0,source:"public aggregate read-side only",formal:"no strategy qualification or new independent data"},null,2));
