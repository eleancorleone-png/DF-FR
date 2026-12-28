function r18Synthetic(run){
 let rules=["rule,signal,sign,band,floor,mode"];let id=0;
 for(let s=0;s<8;s++)for(let d of [1,-1])for(let b of [0,.2,.4])for(let f of [0,.5])for(let m=0;m<4;m++)rules.push([id++,s,d,b,f,m].join(","));
 const cfg={markets:["M","N"],lineages:2,slots:3,shared:1};
 const c={},d={},j=["market,lineage,arm,seed,distinct,occupied,shared_cpu,search_cpu,first,top2,top3,greedy2,greedy3,solo,top,greedy"];
 const make=()=>{j.length=1;for(const market of cfg.markets){c[market]=["lineage,arm,slot,rule,cell,log,exposure,turn,hash"];d[market]=["lineage,arm,slot,rule,test,hash"];
 for(let l=0;l<2;l++)for(const arm of ["Random","Cover"]){
 const ids=arm==="Random"?[0,48+l,96+l]:[0,48+l,144+l];const score=arm==="Random"?[2,2,0]:[2,3,0];
 j.push([market,l,arm,0,3,3,0,0,ids[arm==="Random"?0:1],ids[1],ids[2],ids[1],ids[2],0,0,0].join(","));
 for(let i=0;i<3;i++){const h=ids[i].toString(16).padStart(16,"0");c[market].push([l,arm,i,ids[i],0,score[i],0,0,h].join(","));d[market].push([l,arm,i,ids[i],l===0&&i===1?1:-1,h].join(","))}
 }}
 return {rules:rules.join("\n")+"\n",jobs:j.join("\n")+"\n",candidates:Object.fromEntries(Object.entries(c).map(([k,x])=>[k,x.join("\n")+"\n"])),diagnosis:Object.fromEntries(Object.entries(d).map(([k,x])=>[k,x.join("\n")+"\n"]))}};
 const x=make(),y=run(x,cfg),checks=[];
 function eq(label,a,b){if(a!==b)throw Error(label+":"+a+" != "+b);checks.push(label)}
 eq("R positive slates",y.totals.Random.positive_slates,2);eq("R selected positives",y.totals.Random.positive_winners,0);eq("C selected positives",y.totals.Cover.positive_winners,2);
 eq("signal0 R offer",y.marginals.Random["signal:0"].U,"1/3");eq("signal0 R winner",y.marginals.Random["signal:0"].W,"1/1");
 eq("signal0 R enrichment",y.marginals.Random["signal:0"].Wu,"2/3");eq("signal0 C winner",y.marginals.Cover["signal:0"].W,"0/1");
 eq("signal1 coverage-adjusted P",y.marginals.Cover["signal:1"].Pcoverage,"1/2");eq("signal1 coverage-adjusted U",y.marginals.Cover["signal:1"].Ucoverage,"1/6");eq("signal1 coverage-adjusted W",y.marginals.Cover["signal:1"].Wcoverage,"1/2");eq("signal1 positive share",y.marginals.Cover["signal:1"].P,"1/1");eq("signal1 conditional winner",y.marginals.Cover["signal:1"].Wplus,"1/1");
 eq("signal1 positive enrichment",y.marginals.Cover["signal:1"].Pu,"2/3");eq("signal0 W contrast",y.contrast["signal:0"].Wdiff,"-1/1");eq("offer contrast",y.contrast["signal:0"].Udiff,"0/1");
 eq("zero offer null",y.marginals.Cover["signal:7"].pooled_k_over_n,null);eq("zero offer slates",y.marginals.Cover["signal:7"].zero_offer_slates,4);
 eq("within R pairs",y.collisions.Random.within_market.pairs,2);eq("within R observed",y.collisions.Random.within_market.collisions,2);eq("within R expected",y.collisions.Random.within_market.uniform_independent_choice_expected_count,"2/9");
 eq("across R full overlap expected",y.collisions.Random.across_markets_same_lineage.uniform_independent_choice_expected_count,"2/3");eq("within C observed",y.collisions.Cover.within_market.collisions,0);
 function refusal(label,mut){const z=make();mut(z);let ok=false;try{run(z,cfg)}catch(e){ok=true}eq(label,ok,true)}
 refusal("duplicate dev slot",z=>{let a=z.candidates.M.split("\n");a[2]=a[1];z.candidates.M=a.join("\n")});
 refusal("diagnosis join mismatch",z=>{let a=z.diagnosis.M.split("\n");a[1]=a[1].replace(",0,0, -1",",0,1,-1");let b=a[1].split(",");b[3]="1";a[1]=b.join(",");z.diagnosis.M=a.join("\n")});
 refusal("wrong original winner",z=>{let a=z.jobs.split("\n");let b=a[1].split(",");b[8]="48";a[1]=b.join(",");z.jobs=a.join("\n")});
 refusal("shared front hash mismatch",z=>{let a=z.candidates.M.split("\n");a[4]=a[4].replace(/0{16}$/,"f".repeat(16));z.candidates.M=a.join("\n")});
 refusal("bad grammar",z=>{z.rules=z.rules.replace("0,0,1,0,0,0","0,7,1,0,0,0")});
 const z=make();for(const m of cfg.markets)z.diagnosis[m]=z.diagnosis[m].replace(/,1,([0-9a-f]{16})/g,",-1,$1");
 const zz=run(z,cfg);eq("no positive conditional null",zz.marginals.Random["signal:0"].P,null);
 return {checks:checks.length,labels:checks,result:"PASS_SYNTHETIC_ONLY"};
}
