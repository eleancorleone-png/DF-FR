function independentR19(input,cfg){
const {markets,lineages,slots,shared}=cfg,arms=["Random","Cover"];let checks=0;
function chk(ok,why){checks++;if(!ok)throw Error(why)}
function rows(s,h){let a=s.trimEnd().split(/\r?\n/);chk(a.shift()===h,"header");return a.map(z=>{let x=z.split(",");chk(x.length===h.split(",").length&&!x.some(v=>v.includes('"')),"width");return x})}
function gcd(a,b){a=a<0n?-a:a;while(b)[a,b]=[b,a%b];return a}
function rat(n,d=1n){n=BigInt(n);d=BigInt(d);chk(d>0n,"denom");let g=gcd(n,d);return [n/g,d/g]}
function add(a,b){return rat(a[0]*b[1]+b[0]*a[1],a[1]*b[1])}
function sub(a,b){return rat(a[0]*b[1]-b[0]*a[1],a[1]*b[1])}
function avg(z){if(!z.length)return null;let [n,d]=z.reduce(add,[0n,1n]);return rat(n,d*BigInt(z.length))}
function str(x){return x===null?null:x.join("/")}
function decimal(v){let m=v.match(/^([+-]?)(\d+)(?:\.(\d*))?(?:e([+-]?\d+))?$/i);chk(!!m&&Number.isFinite(+v),"decimal");let f=m[3]||"",e=Number(m[4]||0)-f.length;chk(Math.abs(e)<=400,"exponent");let n=BigInt(m[2]+f)*(m[1]==="-"?-1n:1n);return e>=0?rat(n*10n**BigInt(e)):rat(n,10n**BigInt(-e))}
function sign(x){return x[0]>0n?1:x[0]<0n?-1:0}
const grammar=rows(input.rules,"rule,signal,sign,band,floor,mode");
chk(grammar.length===384,"grammar count");
for(let [i,x] of grammar.entries()){let expectation=[i,Math.floor(i/48),Math.floor(i/24)%2?-1:1,[0,.2,.4][Math.floor(i/8)%3],Math.floor(i/4)%2?.5:0,i%4];chk(expectation.every((v,j)=>v===Number(x[j])),"grammar ordinal")}
const jobs=new Map();for(let x of rows(input.jobs,"market,lineage,arm,seed,distinct,occupied,shared_cpu,search_cpu,first,top2,top3,greedy2,greedy3,solo,top,greedy")){if(!markets.includes(x[0]))continue;let k=x.slice(0,3).join("/");chk(!jobs.has(k)&&Number(x[1])<lineages&&arms.includes(x[2]),"job key");jobs.set(k,+x[8])}
chk(jobs.size===markets.length*lineages*2,"job cardinality");
let slates=[];
for(let m of markets){let c=rows(input.candidates[m],"lineage,arm,slot,rule,cell,log,exposure,turn,hash"),d=rows(input.diagnosis[m],"lineage,arm,slot,rule,test,hash");chk(c.length===lineages*2*slots&&d.length===c.length,"size");let tests=new Map(),groups=new Map();
for(let x of d){let k=x.slice(0,3).join("/");chk(!tests.has(k)&&/^[0-9a-f]{16}$/.test(x[5]),"evaluation key");tests.set(k,x)}
for(let x of c){let k=x.slice(0,3).join("/"),y=tests.get(k);chk(y&&x[3]===y[3]&&/^[0-9a-f]{16}$/.test(x[8]),"join");tests.delete(k);let g=x.slice(0,2).join("/");if(!groups.has(g))groups.set(g,[]);groups.get(g).push({idx:+x[2],rule:+x[3],dev:decimal(x[5]),eval:decimal(y[4]),dh:x[8],eh:y[5],df:+x[5]})}
chk(tests.size===0&&groups.size===2*lineages,"joined all");
for(let l=0;l<lineages;l++){let first;
for(let arm of arms){let a=groups.get(l+"/"+arm);chk(a?.length===slots,"slate size");a.sort((x,y)=>x.idx-y.idx);chk(a.every((x,i)=>x.idx===i&&Number.isInteger(x.rule)&&x.rule>=0&&x.rule<384)&&new Set(a.map(x=>x.rule)).size===slots&&new Set(a.map(x=>x.dh)).size===slots,"unique");let sharedKey=a.slice(0,shared).map(x=>[x.rule,x.dh,str(x.dev)]);if(first)chk(JSON.stringify(first)===JSON.stringify(sharedKey),"shared prefix");else first=sharedKey;let win=[...a].sort((x,y)=>y.df-x.df||x.idx-y.idx)[0];chk(win.rule===jobs.get([m,l,arm].join("/")),"winner");slates.push({m,l,arm,byRule:new Map(a.map(x=>[x.rule,x]))})
}}}
let contrasts={};for(let kind of ["sign_minus_vs_plus","floor_zero_vs_half"]){
let result=slates.map(s=>{let pairs=new Map();for(let [r,a]of s.byRule){let ref;if(kind==="sign_minus_vs_plus"){if(Math.floor(r/24)%2===0)continue;ref=r-24}else {if(Math.floor(r/4)%2!==0)continue;ref=r+4}let b=s.byRule.get(ref);if(!b)continue;let key=r+"/"+ref;chk(!pairs.has(key),"pair identity");pairs.set(key,{a,b,dev:sub(a.dev,b.dev),test:sub(a.eval,b.eval)})}return {m:s.m,l:s.l,arm:s.arm,pairs,remaining:slots-2*pairs.size}});
let both=[];for(let m of markets)for(let l=0;l<lineages;l++){let r=result.find(x=>x.m===m&&x.l===l&&x.arm==="Random"),c=result.find(x=>x.m===m&&x.l===l&&x.arm==="Cover"),pairs=new Map();for(let [k,p] of r.pairs){let q=c.pairs.get(k);if(!q)continue;for(let end of ["a","b"])chk(p[end].rule===q[end].rule&&p[end].dh===q[end].dh&&p[end].eh===q[end].eh&&str(p[end].dev)===str(q[end].dev)&&str(p[end].eval)===str(q[end].eval),"common identity");pairs.set(k,p)}both.push({m,l,pairs,remaining:null})}
function summarize(s){let all=s.flatMap(x=>[...x.pairs.values()]);let matrix=Array.from({length:3},()=>[0,0,0]),positive=Array.from({length:2},()=>[0,0]);for(let p of all){matrix[sign(p.dev)+1][sign(p.test)+1]++;positive[+(sign(p.a.eval)>0)][+(sign(p.b.eval)>0)]++}
let eligible=s.filter(x=>x.pairs.size),per_market=markets.map(m=>{let z=eligible.filter(x=>x.m===m);return {m,eligible_slates:z.length,pairs:z.reduce((n,x)=>n+x.pairs.size,0),dev:str(avg(z.map(x=>avg([...x.pairs.values()].map(p=>p.dev))))),test:str(avg(z.map(x=>avg([...x.pairs.values()].map(p=>p.test)))))}});let parse=x=>x.split("/").map(BigInt);
let sum=a=>a.reduce((x,y)=>x+y,0);
return {slates:s.length,eligible_slates:eligible.length,zero_pair_slates:s.length-eligible.length,eligible_markets:per_market.filter(x=>x.eligible_slates).length,pairs:all.length,unpaired_offered_variants:s.every(x=>x.remaining===null)?null:s.reduce((n,x)=>n+x.remaining,0),dev_target_higher:sum(matrix[2]),dev_reference_higher:sum(matrix[0]),dev_ties:sum(matrix[1]),eval_target_higher:sum(matrix.map(x=>x[2])),eval_reference_higher:sum(matrix.map(x=>x[0])),eval_ties:sum(matrix.map(x=>x[1])),reversal:matrix[0][2]+matrix[2][0],same_order:matrix[0][0]+matrix[2][2],tied_either:sum(matrix[1])+matrix[0][1]+matrix[2][1],dev_reference_eval_target:matrix[0][2],dev_target_eval_reference:matrix[2][0],target_positive_eval:sum(positive[1]),reference_positive_eval:positive[0][1]+positive[1][1],both_positive_eval:positive[1][1],neither_positive_eval:positive[0][0],pooled_dev_mean:str(avg(all.map(x=>x.dev))),pooled_eval_mean:str(avg(all.map(x=>x.test))),hierarchical_dev_mean:str(avg(per_market.filter(x=>x.dev!==null).map(x=>parse(x.dev)))),hierarchical_eval_mean:str(avg(per_market.filter(x=>x.test!==null).map(x=>parse(x.test)))),per_market}
}
contrasts[kind]={Random:summarize(result.filter(x=>x.arm==="Random")),Cover:summarize(result.filter(x=>x.arm==="Cover")),common_exact_pairs:summarize(both)};
}
return {slates:slates.length,offered:slates.length*slots,contrasts,checks}
}