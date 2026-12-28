// R16 pure function used in the actual hosted V8 execution. No external requests or trading.
// For local replay use a checkout of the fixed R15 parent with candidate/diagnosis and index files.
// The wrapper performs the same fixed market and arm aggregation; metadata hashes are in receipt.json.
import fs from "node:fs";
import path from "node:path";
function r16Analyze(devText,testText,oppText,jobsText,market) {
  let checks=0,maxdiff=0;const assert=(q,m)=>{checks++;if(!q)throw Error(m)};const close=(x,y,m,tol=1e-10)=>{const d=Math.abs(x-y);maxdiff=Math.max(maxdiff,d);assert(Number.isFinite(x)&&Number.isFinite(y)&&d<=tol,m+" "+d)};
  function parse(s){const lines=s.trimEnd().split(/\r?\n/);const h=lines.shift().split(",");return lines.map(l=>{const v=l.split(",");assert(v.length===h.length,"CSV shape");return Object.fromEntries(h.map((a,j)=>[a,v[j]]))})}
  function avg(a){return a.reduce((s,x)=>s+x,0)/a.length}
  const key=x=>[x.lineage,x.arm,x.slot,x.rule].join("|");
  const d=parse(devText), t=parse(testText);assert(d.length===1536&&t.length===1536,"row count");
  const tests=new Map(t.map(x=>[key(x),x]));assert(tests.size===1536,"test unique");
  const rows=d.map(x=>{let y=tests.get(key(x));assert(!!y,"key join");let v={lineage:+x.lineage,arm:x.arm,slot:+x.slot,rule:+x.rule,dev:+x.log,e:+x.exposure,u:+x.turn,hash:x.hash,test:+y.test,testHash:y.hash};assert([v.lineage,v.slot,v.rule,v.dev,v.e,v.u,v.test].every(Number.isFinite)&&v.e>=0&&v.e<=1&&v.u>=0&&v.u<=1&&/^[a-f0-9]{16}$/.test(v.hash)&&/^[a-f0-9]{16}$/.test(v.testHash),"finite and range");return v});
  assert(new Set(d.map(key)).size===1536,"dev unique");
  const o=new Map(parse(oppText).filter(x=>x.market===market).map(x=>[x.lineage+"|"+x.arm,x]));
  const j=new Map(parse(jobsText).filter(x=>x.market===market).map(x=>[x.lineage+"|"+x.arm,x]));
  assert(o.size===32&&j.size===32,"summary slice");
  let out=[];
  for(let l=0;l<16;l++){
    const ss={};for(const a of ["Random","Cover"]){const z=rows.filter(x=>x.lineage===l&&x.arm===a).sort((x,y)=>x.slot-y.slot);assert(z.length===48&&z.every((x,i)=>x.slot===i)&&new Set(z.map(x=>x.rule)).size===48&&new Set(z.map(x=>x.hash)).size===48,"slate integrity");ss[a]=z}
    assert(ss.Random.slice(0,24).every((x,k)=>x.rule===ss.Cover[k].rule&&x.hash===ss.Cover[k].hash),"shared front");
    for(const a of ["Random","Cover"]){
      const z=ss[a], ranked=[...z].sort((x,y)=>y.dev-x.dev||x.slot-y.slot), w=ranked[0], tmax=Math.max(...z.map(x=>x.test)), u=avg(z.map(x=>x.test)), ux=avg(z.filter(x=>x.slot!==w.slot).map(x=>x.test)), pos=avg(z.map(x=>+(x.test>0)));
      const dx=avg(z.map(x=>x.dev)), ex=avg(z.map(x=>x.e))/.15, tu=avg(z.map(x=>x.u))/.07, y= z.map(x=>x.dev-dx), X=z.map(x=>x.e/.15-ex), U=z.map(x=>x.u/.07-tu), sdot=(p,q)=>p.reduce((s,x,i)=>s+x*q[i],0);
      const A=1+sdot(X,X), B=sdot(X,U), C=1+sdot(U,U), D=sdot(X,y), E=sdot(U,y), det=A*C-B*B;
      assert(det>0,"ridge determinant");
      const b=(D*C-B*E)/det,c=(A*E-B*D)/det;
      const res=z.map((x,i)=>y[i]-b*X[i]-c*U[i]), ri=[...z].sort((p,q)=>res[q.slot]-res[p.slot]||p.slot-q.slot)[0];
      const dist=x=>Math.abs(x.e-w.e)/.15+Math.abs(x.u-w.u)/.07;
      const mt=z.filter(x=>x.slot!==w.slot).sort((x,y)=>dist(x)-dist(y)||x.slot-y.slot).slice(0,5), matched=avg(mt.map(x=>x.test));
      const v=z.map(x=>x.test-u), cor=sdot(y,v)/Math.sqrt(sdot(y,y)*sdot(v,v));assert(Number.isFinite(cor),"correlation finite");
      const percentile=avg(z.map(x=>x.test<w.test?1:x.test===w.test?.5:0));
      const row={market,lineage:l,arm:a,winner:w.test,uniform:u,uniform_excl:ux,matched,residual:ri.test,top_quartile:avg(ranked.slice(0,12).map(x=>x.test)),bottom_quartile:avg(ranked.slice(-12).map(x=>x.test)),oracle:tmax,positive_fraction:pos,has_positive:+(tmax>0),selected_positive:+(w.test>0),residual_positive:+(ri.test>0),matched_positive:avg(mt.map(x=>+(x.test>0))),promoted:+(w.dev>0),winner_percentile:percentile,correlation:cor,matched_ex_diff:avg(mt.map(x=>Math.abs(x.e-w.e))),matched_turn_diff:avg(mt.map(x=>Math.abs(x.u-w.u))),original_dev:w.dev,selection_loss:u-w.test,matched_loss:matched-w.test,opportunity_gap:tmax-u,regret:tmax-w.test,residual_changed:+(w.slot!==ri.slot)};
      const old=o.get(l+"|"+a), job=j.get(l+"|"+a);
      assert(!!old&&!!job,"summaries present");assert(+job.first===w.rule,"winner id");
      for(const [x,k] of [[w.dev,"development"],[w.test,"winner"],[tmax,"best_possible"],[tmax-w.test,"regret"],[pos,"positive_fraction"],[row.has_positive,"has_positive"],[row.selected_positive,"selected_positive"],[row.promoted,"promoted"],[cor,"correlation"]])close(x,+old[k],k);
      close(w.dev,+job.solo,"job solo");close(row.regret,row.opportunity_gap+row.selection_loss,"gap identity",1e-14);
      // Separate implementation: scan all slots, independently compute uniform and midrank, normal eq using uncentered 3x3 elimination, and five nearest via repeated minimum scan.
      let sw=z[0],best=z[0].test,sum=0,positive=0,below=0,tie=0;for(const q of z){if(q.dev>sw.dev)sw=q;best=Math.max(best,q.test);sum+=q.test;positive+=q.test>0;below+=q.test<w.test;tie+=q.test===w.test}
      assert(sw.slot===w.slot,"scan winner");close(best,tmax,"scan oracle");close(sum/48,u,"scan uniform");close(positive/48,pos,"scan positive");close((below+.5*tie)/48,percentile,"scan percentile");
      const g=[...Array(3)].map(()=>[0,0,0,0]);for(const q of z){const p=[1,q.e/.15,q.u/.07];for(let i=0;i<3;i++){for(let j=0;j<3;j++)g[i][j]+=p[i]*p[j];g[i][3]+=p[i]*q.dev}}g[1][1]++;g[2][2]++;
      for(let k=0;k<3;k++){const p=g[k][k];assert(Math.abs(p)>1e-12,"normal matrix pivot");for(let c0=k;c0<4;c0++)g[k][c0]/=p;for(let i=0;i<3;i++){if(i===k)continue;const m=g[i][k];for(let c0=k;c0<4;c0++)g[i][c0]-=m*g[k][c0]}}
      close(g[1][3],b,"independent beta",1e-11);close(g[2][3],c,"independent beta2",1e-11);
      let r2=z[0],value=-Infinity;for(const q of z){let f=q.dev-g[0][3]-g[1][3]*q.e/.15-g[2][3]*q.u/.07;if(f>value){value=f;r2=q}}
      assert(ri.slot===r2.slot||Math.abs(res[ri.slot]-res[r2.slot])<=1e-12,"ridge winner");
      let used=new Set([w.slot]),ssum=0;for(let q=0;q<5;q++){let pick;for(const x of z)if(!used.has(x.slot)&&(!pick||dist(x)<dist(pick)))pick=x;used.add(pick.slot);ssum+=pick.test}
      close(ssum/5,matched,"scan matched");out.push(row)
    }
  }
  return {market,checks,maxdiff,rows:out}
}
const dataDir=process.argv[2]; if(!dataDir) throw Error("Usage: node r16-analysis.mjs <fixed R15 directory>");
const read=f=>fs.readFileSync(path.join(dataDir,f),"utf8");
const markets=["BRL","CNY","DKK","HKD","INR","MYR","MXN","SGD","ZAR","KRW","THB","EUR","GBP","CAD","JPY","CHF","AUD","NZD","SEK","NOK"];
const perMarket=markets.map(m=>r16Analyze(read("candidates/"+m+".csv"),read("diagnosis/"+m+".csv"),read("opportunity.csv"),read("jobs.csv"),m));
const rows=perMarket.flatMap(x=>x.rows);
const avg=a=>a.reduce((s,x)=>s+x,0)/a.length;
const numeric=Object.keys(rows[0]).filter(k=>typeof rows[0][k]==="number"&&k!=="lineage");
const bymarket=[];let summary={};
for(const arm of ["Random","Cover"]){
 const ms=markets.map(m=>{let v=rows.filter(r=>r.market===m&&r.arm===arm);let out={market:m,arm,...Object.fromEntries(numeric.map(k=>[k,avg(v.map(r=>r[k]))]))};out.residual_lift=out.residual-out.winner;out.quartile_gap=out.top_quartile-out.bottom_quartile;return out});
 bymarket.push(...ms);
 summary[arm]=Object.fromEntries([...numeric,"residual_lift","quartile_gap"].map(k=>[k,avg(ms.map(r=>r[k]))]));
 summary[arm].market_counts=Object.fromEntries(["selection_loss","matched_loss","residual_lift","quartile_gap"].map(k=>[k,{positive:ms.filter(r=>r[k]>0).length,negative:ms.filter(r=>r[k]<0).length,range:[Math.min(...ms.map(r=>r[k])),Math.max(...ms.map(r=>r[k]))]}]));
 summary[arm].exact_counts=Object.fromEntries(["has_positive","selected_positive","residual_positive","promoted","residual_changed"].map(k=>[k,rows.filter(r=>r.arm===arm).reduce((s,r)=>s+r[k],0)]));
}
console.log(JSON.stringify({checks:perMarket.reduce((s,x)=>s+x.checks,0),maxdiff:Math.max(...perMarket.map(x=>x.maxdiff)),summary,bymarket},null,2));
