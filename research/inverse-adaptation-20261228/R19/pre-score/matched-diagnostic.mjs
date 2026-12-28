function r19(input,cfg={markets:["AUD","BRL","CAD","CHF","CNY","DKK","EUR","GBP","HKD","INR","JPY","KRW","MXN","MYR","NOK","NZD","SEK","SGD","THB","ZAR"],lineages:16,slots:48,shared:24}) {
 const {markets,lineages,slots,shared}=cfg, arms=["Random","Cover"];
 const check=(x,m)=>{if(!x)throw Error(m)};
 const gcd=(a,b)=>{a=a<0n?-a:a;while(b){let t=a%b;a=b;b=t}return a};
 const Q=(n,d=1)=>{n=BigInt(n);d=BigInt(d);check(d>0n,"DENOM");const g=gcd(n,d);return [n/g,d/g]};
 const add=(a,b)=>Q(a[0]*b[1]+b[0]*a[1],a[1]*b[1]),sub=(a,b)=>add(a,Q(-b[0],b[1]));
 const sum=x=>x.reduce(add,Q(0));const avg=x=>{if(!x.length)return null;let q=sum(x);return Q(q[0],q[1]*BigInt(x.length))};
 const out=q=>q===null?null:q[0]+"/"+q[1];
 const sg=q=>q[0]>0n?1:q[0]<0n?-1:0;
 function decimal(x){
  check(typeof x==="string"&&Number.isFinite(Number(x)),"NUMBER");
  const m=x.match(/^([+-]?)(\d+)(?:\.(\d*))?(?:[eE]([+-]?\d+))?$/);check(m,"DECIMAL");
  const f=m[3]||"",ex=Number(m[4]||0)-f.length;check(Math.abs(ex)<=400,"EXPONENT");
  const n=BigInt(m[2]+f)*(m[1]==="-"?-1n:1n);
  return ex>=0?Q(n*10n**BigInt(ex)):Q(n,10n**BigInt(-ex));
 }
 const int=(x,m)=>{check(/^\d+$/.test(x)&&Number.isSafeInteger(Number(x)),m);return Number(x)};
 const csv=(s,h)=>{const a=s.replace(/\r\n/g,"\n").split("\n");if(a.at(-1)==="")a.pop();check(a.shift()===h,"HEADER");const keys=h.split(",");return a.map(l=>{const v=l.split(",");check(v.length===keys.length&&!v.some(x=>x.includes('"')),"WIDTH");return Object.fromEntries(keys.map((k,i)=>[k,v[i]]))})};
 const rules=csv(input.rules,"rule,signal,sign,band,floor,mode"),ruleMap=new Map();
 let id=0;
 for(let signal=0;signal<8;signal++)for(const sign of [1,-1])for(const band of [0,.2,.4])for(const floor of [0,.5])for(let mode=0;mode<4;mode++){
  const a=rules[id], t=[signal,sign,band,floor,mode];check(a&&int(a.rule,"RULE_ID")===id&&["signal","sign","band","floor","mode"].every((k,i)=>Number(a[k])===t[i]),"RULE_GRAMMAR");ruleMap.set(id,t);id++;
 }
 check(rules.length===384,"RULE_COUNT");
 const jobs=new Map();
 for(const j of csv(input.jobs,"market,lineage,arm,seed,distinct,occupied,shared_cpu,search_cpu,first,top2,top3,greedy2,greedy3,solo,top,greedy")){
  if(!markets.includes(j.market))continue;
  const l=int(j.lineage,"JOB_LINEAGE"),k=[j.market,l,j.arm].join("|");check(l<lineages&&arms.includes(j.arm)&&!jobs.has(k),"JOB_SCOPE");jobs.set(k,int(j.first,"JOB_RULE"));
 }
 check(jobs.size===markets.length*lineages*arms.length,"JOB_COUNT");
 for(const key of ["candidates","diagnosis"])check(Object.keys(input[key]).sort().join(",")===markets.slice().sort().join(","),"MARKET_SCOPE");
 const slates=[];
 for(const m of markets){
  const c=csv(input.candidates[m],"lineage,arm,slot,rule,cell,log,exposure,turn,hash");
  const d=csv(input.diagnosis[m],"lineage,arm,slot,rule,test,hash");
  check(c.length===lineages*2*slots&&d.length===c.length,"ROW_COUNT");
  const key=x=>{let l=int(x.lineage,"LINEAGE"),i=int(x.slot,"SLOT"),r=int(x.rule,"RULE");check(l<lineages&&i<slots&&ruleMap.has(r)&&arms.includes(x.arm),"ROW_SCOPE");return [l,x.arm,i,r].join("|")};
  const evals=new Map(),buckets=new Map();
  for(const x of d){let k=key(x);check(!evals.has(k)&&/^[0-9a-f]{16}$/.test(x.hash),"DIAG_DUP");evals.set(k,{test:decimal(x.test),testHash:x.hash})}
  for(const x of c){let k=key(x);check(evals.has(k)&&/^[0-9a-f]{16}$/.test(x.hash),"BAD_JOIN");let y=evals.get(k);evals.delete(k);let b=[x.lineage,x.arm].join("|");if(!buckets.has(b))buckets.set(b,[]);buckets.get(b).push({slot:Number(x.slot),rule:Number(x.rule),dev:decimal(x.log),devFloat:Number(x.log),devHash:x.hash,...y})}
  check(!evals.size,"JOIN_REMAINDER");
  for(let l=0;l<lineages;l++){
   let front=null;
   for(const arm of arms){
    const a=buckets.get([l,arm].join("|"));check(a&&a.length===slots,"SLATE_COUNT");a.sort((x,y)=>x.slot-y.slot);
    check(a.every((x,i)=>x.slot===i)&&new Set(a.map(x=>x.rule)).size===slots&&new Set(a.map(x=>x.devHash)).size===slots,"SLATE_DUP");
    const f=a.slice(0,shared).map(x=>[x.rule,x.devHash,out(x.dev)]);if(front===null)front=f;else check(JSON.stringify(front)===JSON.stringify(f),"SHARED_FRONT");
    const w=a.reduce((x,y)=>y.devFloat>x.devFloat?y:x);check(w.rule===jobs.get([m,l,arm].join("|")),"JOB_WINNER");
    // Original winner identity validated with the old IEEE numeric stable ranking.
    // The new differences use exact printed decimal archive values only.
    slates.push({m,l,arm,a});
   }
  }
 }
 const definitions=[{name:"sign_minus_vs_plus",index:1,target:-1,reference:1},{name:"floor_zero_vs_half",index:3,target:0,reference:.5}];
 const output={};
 for(const def of definitions){
  const records=[];
  for(const s of slates){
   const groups=new Map();
   for(const x of s.a){const t=ruleMap.get(x.rule),k=t.filter((_,i)=>i!==def.index).join("|");if(!groups.has(k))groups.set(k,new Map());const g=groups.get(k);check(!g.has(t[def.index]),"PAIR_VARIANT_DUP");g.set(t[def.index],x)}
   let pairs=[],incomplete=0;
   for(const [k,g] of groups){if(!g.has(def.target)||!g.has(def.reference)){incomplete++;continue}
    let a=g.get(def.target),b=g.get(def.reference);
    pairs.push({k,a,b,dev:sub(a.dev,b.dev),test:sub(a.test,b.test)});
   }
   check(2*pairs.length+incomplete===slots,"PAIR_PARTITION");
   records.push({...s,pairs,incomplete});
  }
  function summarize(rr){
   const all=rr.flatMap(s=>s.pairs), eligible=rr.filter(s=>s.pairs.length>0);
   const count=(fn)=>all.filter(fn).length;
   const perMarket=markets.map(m=>{let z=eligible.filter(s=>s.m===m);return {m,eligible_slates:z.length,pairs:z.reduce((x,s)=>x+s.pairs.length,0),dev:avg(z.map(s=>avg(s.pairs.map(p=>p.dev)))),test:avg(z.map(s=>avg(s.pairs.map(p=>p.test))))}});
   const by=k=>avg(perMarket.map(m=>m[k]).filter(x=>x!==null));
   const rev=count(p=>sg(p.dev)*sg(p.test)===-1),same=count(p=>sg(p.dev)*sg(p.test)===1);
   const tied=all.length-rev-same;
   return {slates:rr.length,eligible_slates:eligible.length,zero_pair_slates:rr.length-eligible.length,eligible_markets:perMarket.filter(x=>x.eligible_slates>0).length,pairs:all.length,unpaired_offered_variants:rr.every(s=>s.incomplete===null)?null:rr.reduce((a,s)=>a+s.incomplete,0),
    dev_target_higher:count(p=>sg(p.dev)>0),dev_reference_higher:count(p=>sg(p.dev)<0),dev_ties:count(p=>sg(p.dev)===0),
    eval_target_higher:count(p=>sg(p.test)>0),eval_reference_higher:count(p=>sg(p.test)<0),eval_ties:count(p=>sg(p.test)===0),
    reversal:rev,same_order:same,tied_either:tied,dev_reference_eval_target:count(p=>sg(p.dev)<0&&sg(p.test)>0),dev_target_eval_reference:count(p=>sg(p.dev)>0&&sg(p.test)<0),
    target_positive_eval:count(p=>sg(p.a.test)>0),reference_positive_eval:count(p=>sg(p.b.test)>0),both_positive_eval:count(p=>sg(p.a.test)>0&&sg(p.b.test)>0),neither_positive_eval:count(p=>sg(p.a.test)<=0&&sg(p.b.test)<=0),
    pooled_dev_mean:out(avg(all.map(p=>p.dev))),pooled_eval_mean:out(avg(all.map(p=>p.test))),hierarchical_dev_mean:out(by("dev")),hierarchical_eval_mean:out(by("test")),
    per_market:perMarket.map(m=>({...m,dev:out(m.dev),test:out(m.test)}))};
  }
  const grouped={};for(const arm of arms)grouped[arm]=summarize(records.filter(x=>x.arm===arm));
  const matched=[];
  for(const m of markets)for(let l=0;l<lineages;l++){
   let r=records.find(x=>x.m===m&&x.l===l&&x.arm==="Random"),c=records.find(x=>x.m===m&&x.l===l&&x.arm==="Cover"),cm=new Map(c.pairs.map(x=>[x.k,x]));
   let p=r.pairs.filter(x=>cm.has(x.k));for(const x of p){let y=cm.get(x.k);check(["a","b"].every(k=>x[k].rule===y[k].rule&&x[k].devHash===y[k].devHash&&x[k].testHash===y[k].testHash&&out(x[k].dev)===out(y[k].dev)&&out(x[k].test)===out(y[k].test)),"COMMON_PAIR_IDENTITY")}
   matched.push({m,l,pairs:p,incomplete:null});
  }
  output[def.name]={...grouped,common_exact_pairs:summarize(matched),common_scope:"Only exact same two grammar IDs and dev/test hashes and printed score values in both arms; not a third independently sampled arm."};
 }
 return {scope:"Retrospective observed grammar-factor pairs on archived slates only; no causal risk-equivalence, inference, scoring, action or replacement.",slates:slates.length,offered:slates.length*slots,contrasts:output};
}
