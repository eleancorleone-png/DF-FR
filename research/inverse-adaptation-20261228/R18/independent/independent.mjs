function independentR18(input, cfg) {
const {markets,lineages,slots,shared}=cfg;
const arms=['Random','Cover'];const factors={signal:[0,1,2,3,4,5,6,7],sign:[1,-1],band:[0,.2,.4],floor:[0,.5],mode:[0,1,2,3]};
let levels=Object.entries(factors).flatMap(([f,a])=>a.map(v=>f+':'+v)), checks=0;
function chk(x,m){checks++;if(!x)throw Error(m)}
function csv(s,header){let lines=s.trimEnd().split(/\r?\n/), h=lines.shift();chk(h===header,'header');return lines.map(l=>{let z=l.split(',');chk(z.length===header.split(',').length&&!z.some(x=>x.includes('"')),'width');return z})}
function gcd(a,b){a=a<0n?-a:a;while(b!==0n)[a,b]=[b,a%b];return a}
function fraction(n,d=1){n=BigInt(n);d=BigInt(d);if(d<=0n)throw Error('denom');let g=gcd(n,d);return {n:n/g,d:d/g}}
function plus(a,b){return fraction(a.n*b.d+b.n*a.d,a.d*b.d)}
function sub(a,b){return plus(a,{n:-b.n,d:b.d})}
function mean(a){if(!a.length)return null;let s=a.reduce(plus,fraction(0));return fraction(s.n,s.d*BigInt(a.length))}
function show(a){return a===null?null:a.n+'/'+a.d}
function dec(s){const m=s.match(/^([+-]?)(\d*)(?:\.(\d*))?(?:e([+-]?\d+))?$/i);chk(!!m&&!!(m[2]||m[3]),'decimal');const digits=BigInt((m[2]||'')+(m[3]||''));const e=Number(m[4]||0)-(m[3]||'').length;chk(Number.isFinite(Number(s))&&Math.abs(e)<1000,'finite');return e>=0?fraction((m[1]==='-'?-digits:digits)*10n**BigInt(e)):fraction(m[1]==='-'?-digits:digits,10n**BigInt(-e))}
function greater(a,b){return a.n*b.d>b.n*a.d}
let rr=csv(input.rules,'rule,signal,sign,band,floor,mode'), ruleKeys=rr.map((r,i)=>{let p=i, vals=[];let f=Object.entries(factors);for(let j=f.length-1;j>=0;j--){let [k,v]=f[j];vals.unshift(v[p%v.length]);p=Math.floor(p/v.length)}chk(Number(r[0])===i&&vals.every((v,j)=>v===Number(r[j+1])),'grammar');return vals.map((v,j)=>f[j][0]+':'+v)});
chk(rr.length===384,'rule count');
let j=csv(input.jobs,'market,lineage,arm,seed,distinct,occupied,shared_cpu,search_cpu,first,top2,top3,greedy2,greedy3,solo,top,greedy'), jobs=new Map();
for(let a of j){if(!markets.includes(a[0]))continue;let k=a.slice(0,3).join('/');chk(!jobs.has(k),'job repeat');jobs.set(k,Number(a[8]))}
let slates=[];
for(let m of markets){
const c=csv(input.candidates[m],'lineage,arm,slot,rule,cell,log,exposure,turn,hash');
const d=csv(input.diagnosis[m],'lineage,arm,slot,rule,test,hash');
chk(c.length===lineages*slots*2&&d.length===c.length,'rows');
let ds=new Map();for(let a of d){let k=a.slice(0,3).join('/');chk(!ds.has(k)&&/^[0-9a-f]{16}$/.test(a[5]),'diag uniqueness');ds.set(k,[Number(a[3]),dec(a[4]).n>0n])}
let ss=new Map();
for(let a of c){let k=a.slice(0,3).join('/'), b=ds.get(k);chk(b&&Number(a[3])===b[0]&&/^[0-9a-f]{16}$/.test(a[8]),'join');ds.delete(k);let slate=a.slice(0,2).join('/');if(!ss.has(slate))ss.set(slate,[]);ss.get(slate).push({i:Number(a[2]),r:Number(a[3]),s:dec(a[5]),txt:a[5],h:a[8],p:b[1]})}
chk(ds.size===0&&ss.size===2*lineages,'complete');
for(let l=0;l<lineages;l++){let sharedRef;
for(let arm of arms){let a=ss.get(l+'/'+arm);chk(a?.length===slots,'slate count');a.sort((x,y)=>x.i-y.i);chk(a.every((x,i)=>x.i===i&&x.r>=0&&x.r<384)&&new Set(a.map(x=>x.r)).size===slots&&new Set(a.map(x=>x.h)).size===slots,'slot unique');
let front=a.slice(0,shared).map(x=>[x.r,x.h,show(x.s)]);if(sharedRef)chk(JSON.stringify(sharedRef)===JSON.stringify(front),'shared');else sharedRef=front;
let win=a[0];for(let x of a.slice(1))if(greater(x.s,win.s))win=x;chk(win.r===jobs.get([m,l,arm].join('/')),'original winner');
let counts=Object.fromEntries(levels.map(x=>[x,[0,0,0]]));let bits=0n,K=0;
for(let x of a){bits|=1n<<BigInt(x.r);K+=+x.p;for(let f of ruleKeys[x.r]){counts[f][0]++;counts[f][1]+=+x.p;counts[f][2]+=+(x.r===win.r)}}
slates.push({m,l,arm,bits,win:win.r,wp:win.p,K,counts});
}}}
let totals={},marginals={},contrast={},collisions={};
const grouped=(s,k)=>Array.from(Map.groupBy(s,x=>x[k]).values());
for(let arm of arms){
let s=slates.filter(x=>x.arm===arm);let p=s.filter(x=>x.K>0);
totals[arm]={slates:s.length,offers:s.length*slots,positive_slates:p.length,positive_candidates:p.reduce((n,x)=>n+x.K,0),positive_winners:s.filter(x=>x.wp).length,zero_positive_slates:s.length-p.length};marginals[arm]={};
for(let l of levels){
let n=s.reduce((n,x)=>n+x.counts[l][0],0), k=s.reduce((n,x)=>n+x.counts[l][1],0);
function macro(a,fn){return mean(grouped(a,'m').map(g=>mean(g.map(fn))))}
const u=x=>fraction(x.counts[l][0],slots),w=x=>fraction(x.counts[l][2]),q=x=>fraction(x.counts[l][1],x.K);
let U=macro(s,u),W=macro(s,w),Up=macro(p,u),Wp=macro(p,w),P=macro(p,q);
marginals[arm][l]={U:show(U),W:show(W),Wu:show(sub(W,U)),Uplus:show(Up),Wplus:show(Wp),P:show(P),Ucoverage:show(macro(s,x=>x.K?u(x):fraction(0))),Wcoverage:show(macro(s,x=>x.K?w(x):fraction(0))),Pcoverage:show(macro(s,x=>x.K?q(x):fraction(0))),Pu:show(P===null?null:sub(P,Up)),WpP:show(P===null?null:sub(Wp,P)),n,k,pooled_k_over_n:show(n?fraction(k,n):null),zero_offer_slates:s.filter(x=>x.counts[l][0]===0).length,conditional_markets:new Set(p.map(x=>x.m)).size};
}
function bitCount(x){let n=0;while(x){n++;x&=x-1n}return n}
function collisionsOf(g){let pairs=0,hits=0,inter=0;for(const a of g)for(let i=1;i<a.length;i++)for(let j=0;j<i;j++){pairs++;hits+=+(a[i].win===a[j].win);inter+=bitCount(a[i].bits&a[j].bits)}return {pairs,collisions:hits,intersection_sum:inter,observed_rate:pairs?show(fraction(hits,pairs)):null,uniform_independent_choice_expected_count:show(fraction(inter,slots**2)),uniform_independent_choice_expected_rate:pairs?show(fraction(inter,pairs*slots**2)):null}}
collisions[arm]={within_market:collisionsOf(grouped(s,'m')),across_markets_same_lineage:collisionsOf(grouped(s,'l'))};
}
function read(s){let [n,d]=s.split('/').map(BigInt);return fraction(n,d)}
for(let l of levels){let c=marginals.Cover[l],r=marginals.Random[l];let Wdiff=sub(read(c.W),read(r.W)), Udiff=sub(read(c.U),read(r.U));chk(show(Wdiff)===show(plus(Udiff,sub(read(c.Wu),read(r.Wu)))),'identity');contrast[l]={Wdiff:show(Wdiff),Udiff:show(Udiff),Cover_enrichment:c.Wu,Random_enrichment:r.Wu}}
return {checks,totals,marginals,contrast,collisions}
}