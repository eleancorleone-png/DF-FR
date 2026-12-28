function r18(input, cfg={markets:["AUD","BRL","CAD","CHF","CNY","DKK","EUR","GBP","HKD","INR","JPY","KRW","MXN","MYR","NOK","NZD","SEK","SGD","THB","ZAR"],lineages:16,slots:48,shared:24,expected:{Random:[174,14,558],Cover:[221,17,889]}}) {
  const fail=x=>{throw Error(x)}, check=(x,m)=>{if(!x)fail(m)};
  const arms=["Random","Cover"], factors={signal:[0,1,2,3,4,5,6,7],sign:[1,-1],band:[0,.2,.4],floor:[0,.5],mode:[0,1,2,3]};
  const levels=Object.entries(factors).flatMap(([f,vals])=>vals.map(v=>[f,v,f+":"+v]));
  const {markets,lineages,slots,shared}=cfg;
  const gcd=(a,b)=>{a=a<0n?-a:a;while(b){let c=a%b;a=b;b=c}return a};
  const Q=(n,d=1)=>{n=BigInt(n);d=BigInt(d);check(d>0n,"DENOM");let g=gcd(n,d);return [n/g,d/g]};
  const add=(a,b)=>Q(a[0]*b[1]+b[0]*a[1],a[1]*b[1]);
  const neg=a=>Q(-a[0],a[1]), sub=(a,b)=>add(a,neg(b));
  const sum=xs=>xs.reduce(add,Q(0)), avg=xs=>xs.length?Q(sum(xs)[0],sum(xs)[1]*BigInt(xs.length)):null;
  const out=x=>x===null?null:x[0]+"/"+x[1];
  const n=(x,m)=>{check(typeof x==="string"&&/^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$/.test(x)&&Number.isFinite(Number(x)),m);return Number(x)};
  const int=(x,m)=>{check(/^\d+$/.test(x)&&Number.isSafeInteger(Number(x)),m);return Number(x)};
  const csv=(s,header)=>{
    check(typeof s==="string","CSV_TYPE"); const lines=s.replace(/\r\n/g,"\n").split("\n"); if(lines.at(-1)==="")lines.pop();
    check(lines.shift()===header,"CSV_HEADER");
    return lines.map(l=>{let a=l.split(",");check(a.length===header.split(",").length&&a.every(x=>!x.includes('"')),"CSV_WIDTH");return Object.fromEntries(header.split(",").map((h,i)=>[h,a[i]]))})
  };
  const ruleHeader="rule,signal,sign,band,floor,mode";
  const r=csv(input.rules,ruleHeader), rules=new Map();
  let rid=0;
  for(const signal of factors.signal)for(const sign of factors.sign)for(const band of factors.band)for(const floor of factors.floor)for(const mode of factors.mode){
    let a=r[rid];check(a&&int(a.rule,"RULE_ID")===rid&&[signal,sign,band,floor,mode].every((v,i)=>n(a[Object.keys(factors)[i]],"RULE_FACTOR")===v),"RULE_GRAMMAR");
    rules.set(rid,{signal,sign,band,floor,mode});rid++;
  }
  check(r.length===rid&&rid===384,"RULE_COUNT");
  const jobHeader="market,lineage,arm,seed,distinct,occupied,shared_cpu,search_cpu,first,top2,top3,greedy2,greedy3,solo,top,greedy";
  const jobs=csv(input.jobs,jobHeader), jm=new Map();
  for(const j of jobs){if(!markets.includes(j.market))continue;
    const l=int(j.lineage,"JOB_LINEAGE");check(l<lineages&&arms.includes(j.arm),"JOB_SCOPE");
    const key=[j.market,l,j.arm].join("|");check(!jm.has(key),"JOB_DUP");jm.set(key,int(j.first,"JOB_FIRST"));
  }
  check(jm.size===markets.length*lineages*2,"JOB_COUNT");
  check(Object.keys(input.candidates).sort().join(",")===markets.slice().sort().join(",")&&Object.keys(input.diagnosis).sort().join(",")===markets.slice().sort().join(","),"MARKETS");
  const all=[];
  for(const m of markets){
    const c=csv(input.candidates[m],"lineage,arm,slot,rule,cell,log,exposure,turn,hash");
    const d=csv(input.diagnosis[m],"lineage,arm,slot,rule,test,hash");
    check(c.length===lineages*2*slots&&d.length===c.length,"SOURCE_ROWS");
    const dk=new Map();
    function key(x){const l=int(x.lineage,"LINEAGE"),i=int(x.slot,"SLOT"),rule=int(x.rule,"RULE");check(l<lineages&&i<slots&&rules.has(rule)&&arms.includes(x.arm),"ROW_SCOPE");return [l,x.arm,i,rule].join("|")}
    for(const x of d){let k=key(x);check(!dk.has(k)&&/^[0-9a-f]{16}$/.test(x.hash),"DIAG_DUP_HASH");dk.set(k,n(x.test,"TEST_NUMBER")>0)}
    const buckets=new Map();
    for(const x of c){let k=key(x);check(dk.has(k)&&/^[0-9a-f]{16}$/.test(x.hash),"JOIN_OR_HASH");let positive=dk.get(k);dk.delete(k);let a=[x.lineage,x.arm].join("|");if(!buckets.has(a))buckets.set(a,[]);buckets.get(a).push({slot:Number(x.slot),rule:Number(x.rule),hash:x.hash,dev:n(x.log,"DEV_NUMBER"),positive})}
    check(dk.size===0,"JOIN_REMAINDER");
    for(let l=0;l<lineages;l++){
      let front=null;
      for(const arm of arms){
        const a=buckets.get([l,arm].join("|"));check(a&&a.length===slots,"SLATE_ROWS");a.sort((x,y)=>x.slot-y.slot);
        check(a.every((x,i)=>x.slot===i)&&new Set(a.map(x=>x.rule)).size===slots&&new Set(a.map(x=>x.hash)).size===slots,"SLATE_UNIQUE");
        const f=a.slice(0,shared).map(x=>[x.rule,x.hash,x.dev]);if(front===null)front=f;else check(JSON.stringify(f)===JSON.stringify(front),"FRONT_SHARED");
        const win=a.reduce((w,x)=>x.dev>w.dev?x:w,a[0]);check(win.rule===jm.get([m,l,arm].join("|")),"WINNER_ID");
        const K=a.filter(x=>x.positive).length;
        all.push({m,l,arm,a,win,K,set:new Set(a.map(x=>x.rule))});
      }
    }
  }
  const agg={}; const totals={};
  for(const arm of arms){
    const s=all.filter(x=>x.arm===arm), positive=s.filter(x=>x.K>0);
    totals[arm]={slates:s.length,offers:s.length*slots,positive_slates:positive.length,positive_candidates:s.reduce((p,x)=>p+x.K,0),positive_winners:s.filter(x=>x.win.positive).length,zero_positive_slates:s.length-positive.length};
    if(cfg.expected){check(totals[arm].positive_slates===cfg.expected[arm][0]&&totals[arm].positive_winners===cfg.expected[arm][1],"R15_R16_COUNT");if(cfg.expected[arm].length===3)check(totals[arm].positive_candidates===cfg.expected[arm][2],"R16_POSITIVE_COUNT")}
    agg[arm]={};
    for(const [f,v,label] of levels){
      const rows=s.map(x=>{const matches=a=>rules.get(a.rule)[f]===v;const N=x.a.filter(matches).length,k=x.a.filter(a=>matches(a)&&a.positive).length;return {...x,N,k,U:Q(N,slots),W:Q(matches(x.win)?1:0),P:x.K?Q(k,x.K):null}});
      const market=markets.map(m=>{const z=rows.filter(x=>x.m===m),p=z.filter(x=>x.K>0);return {m, U:avg(z.map(x=>x.U)),W:avg(z.map(x=>x.W)),Uplus:avg(p.map(x=>x.U)),Wplus:avg(p.map(x=>x.W)),P:avg(p.map(x=>x.P)),positive_slates:p.length}});
      const M=key=>avg(market.map(x=>x[key]).filter(x=>x!==null));
      const U=M("U"),W=M("W"),Up=M("Uplus"),Wp=M("Wplus"),P=M("P");
      const N=rows.reduce((x,y)=>x+y.N,0),k=rows.reduce((x,y)=>x+y.k,0);
      const coverage=key=>avg(rows.map(x=>x.K>0?x[key]:Q(0)));
      agg[arm][label]={U:out(U),W:out(W),Wu:out(sub(W,U)),Uplus:out(Up),Wplus:out(Wp),P:out(P),Ucoverage:out(coverage("U")),Wcoverage:out(coverage("W")),Pcoverage:out(coverage("P")),Pu:out(P===null?null:sub(P,Up)),WpP:out(P===null?null:sub(Wp,P)),n:N,k,pooled_k_over_n:out(N?Q(k,N):null),zero_offer_slates:rows.filter(x=>x.N===0).length,conditional_markets:market.filter(x=>x.positive_slates).length};
    }
  }
  const read=s=>{const [n,d]=s.split("/").map(BigInt);return Q(n,d)};
  const contrast={};
  for(const [, ,label] of levels){const c=agg.Cover[label],r=agg.Random[label];const Wdiff=sub(read(c.W),read(r.W));const Udiff=sub(read(c.U),read(r.U)), enrichC=read(c.Wu),enrichR=read(r.Wu);check(out(Wdiff)===out(add(Udiff,sub(enrichC,enrichR))),"DECOMPOSITION");contrast[label]={Wdiff:out(Wdiff),Udiff:out(Udiff),Cover_enrichment:out(enrichC),Random_enrichment:out(enrichR)}}
  for(const arm of arms) for(const f of Object.keys(factors)){
    for(const k of ["U","W","Uplus","Wplus","P"]){const vals=levels.filter(x=>x[0]===f).map(x=>agg[arm][x[2]][k]);check(vals.every(x=>x===null)||out(sum(vals.map(read)))==="1/1","FACTOR_MASS")}
  }
  function collision(groups){let pairs=0,collisions=0,intersection=0;for(const g of groups){for(let i=0;i<g.length;i++)for(let j=i+1;j<g.length;j++){const a=g[i],b=g[j];pairs++;collisions+=Number(a.win.rule===b.win.rule);for(const x of a.set)intersection+=Number(b.set.has(x))}}return {pairs,collisions,intersection_sum:intersection,observed_rate:pairs?out(Q(collisions,pairs)):null,uniform_independent_choice_expected_count:out(Q(intersection,slots*slots)),uniform_independent_choice_expected_rate:pairs?out(Q(intersection,pairs*slots*slots)):null}}
  const collisions={};for(const arm of arms){const a=all.filter(x=>x.arm===arm);collisions[arm]={within_market:collision(markets.map(m=>a.filter(x=>x.m===m))),across_markets_same_lineage:collision(Array.from({length:lineages},(_,l)=>a.filter(x=>x.l===l)))}}
  return {totals,marginals:agg,contrast,collisions,scope:"Descriptive fixed-archive grammar-ID diagnostics; no p-value, economic mechanism identity, behavior-equivalence across markets, model rerun, or inference."};
}
