// Reproducible Node equivalent of executed V8 15-check read-side arithmetic.
// This saved version adds source blob verification; not rerun.
import fs from "node:fs";import crypto from "node:crypto";
const raw=fs.readFileSync(process.argv[2]);const sha=crypto.createHash("sha1").update(Buffer.concat([Buffer.from("blob "+raw.length+"\0"),raw])).digest("hex");
if(sha!=="760cd760a33cf3f1464625c1c2581d0f195259e7")throw Error("source blob mismatch");
const p=JSON.parse(raw),f=p.stored_readonly_funnel;
const F=s=>{let[a,b="1"]=s.split("/");return [BigInt(a),BigInt(b)]},cmp=([a,b],[c,d])=>a*d-c*b;
const sub=([a,b],[c,d])=>{let x=a*d-c*b,y=b*d,z=x<0n?-x:x,w=y;while(w!==0n)[z,w]=[w,z%w];return[x/z,y/z]};
const min=a=>a.reduce((x,y)=>cmp(x,y)<0n?x:y),max=a=>a.reduce((x,y)=>cmp(x,y)>0n?x:y),eq=(x,y)=>cmp(x,y)===0n;
const count={};for(const r of f.rows)count[r.disposition]=(count[r.disposition]??0)+1;
let n=0,all=[];
for(const r of f.rows.filter(x=>x.disposition==="SCORED")){
 const z=r.marked_net_risk,d=[F(z["dev-reversal"].return_exact),F(z["dev-alternating"].return_exact)],dd=[F(z["dev-reversal"].drawdown_exact),F(z["dev-alternating"].drawdown_exact)],c=F(z["calibration-repeated-jump"].return_exact),cd=F(z["calibration-repeated-jump"].drawdown_exact);
 const D=sub(min(d),max(dd)),P=sub(min([...d,c]),max([...dd,cd])),eligibility=min(d)[0]>0n&&D[0]>0n;
 if(!eq(D,F(r.ranking.D))||!eq(P,F(r.ranking.P))||eligibility!==r.ranking.eligible)throw Error("mismatch");
 n+=3;all.push({attempt:r.attempt,identity:r.candidate_id,D:r.ranking.D,P:r.ranking.P,eligible:eligibility,dev_returns:d.map(x=>Number(x[0])/Number(x[1])),dev_DDs:dd.map(x=>Number(x[0])/Number(x[1])),cal_return:Number(c[0])/Number(c[1]),cal_DD:Number(cd[0])/Number(cd[1]),failure:min(d)[0]<=0n?"NONPOSITIVE_DEV_MIN":D[0]<=0n?"DEV_D_NONPOSITIVE":null});
}
console.log(JSON.stringify({count,distinctGenerated:f.attempts-count.GENERATION_DUPLICATE,scored:all,checks:n,nom:f.nominations},null,2));
