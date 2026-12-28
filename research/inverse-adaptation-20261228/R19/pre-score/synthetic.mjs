function syntheticR19(run){
 const cfg={markets:["M","N"],lineages:2,slots:4,shared:1};
 const headers={rules:"rule,signal,sign,band,floor,mode",jobs:"market,lineage,arm,seed,distinct,occupied,shared_cpu,search_cpu,first,top2,top3,greedy2,greedy3,solo,top,greedy",candidates:"lineage,arm,slot,rule,cell,log,exposure,turn,hash",diagnosis:"lineage,arm,slot,rule,test,hash"};
 function make(){
 let rules=[headers.rules],id=0,jobs=[headers.jobs],candidates={},diagnosis={};
 for(let signal=0;signal<8;signal++)for(let sign of [1,-1])for(let band of [0,.2,.4])for(let floor of [0,.5])for(let mode=0;mode<4;mode++)rules.push([id++,signal,sign,band,floor,mode].join(","));
 for(const m of cfg.markets){let c=[headers.candidates],d=[headers.diagnosis];
 for(let l=0;l<2;l++)for(const arm of ["Random","Cover"]){
  const ids=l===1?[0,49,98,147]:arm==="Random"?[0,24,4,28]:[0,24,4,48];
  const dev={0:"0.2",24:"0.1",4:"0.3",28:"0.2",48:"0.0",49:"0.3",98:"0.1",147:"0.1"},test={0:"-0.1",24:"0.2",4:"-0.2",28:"0.3",48:"-0.2",49:"0.2",98:"0.2",147:"0.2"};
  const winner=ids.reduce((a,b)=>Number(dev[b])>Number(dev[a])?b:a);
  jobs.push([m,l,arm,0,4,4,0,0,winner,ids[1],ids[2],ids[1],ids[2],0,0,0].join(","));
  ids.forEach((x,i)=>{let h=x.toString(16).padStart(16,"0");c.push([l,arm,i,x,0,dev[x],0,0,h].join(","));d.push([l,arm,i,x,test[x],h].join(","))})
 }
 candidates[m]=c.join("\n")+"\n";diagnosis[m]=d.join("\n")+"\n";
 }return {rules:rules.join("\n")+"\n",jobs:jobs.join("\n")+"\n",candidates,diagnosis}}
 const x=run(make(),cfg),s=x.contrasts.sign_minus_vs_plus,f=x.contrasts.floor_zero_vs_half, checks=[];
 function eq(k,a,b){if(a!==b)throw Error(k+":"+a+" != "+b);checks.push(k)}
 eq("sign Random pairs",s.Random.pairs,4);eq("sign Cover pairs",s.Cover.pairs,2);eq("sign Random missing slates",s.Random.zero_pair_slates,2);
 eq("sign dev negative",s.Random.dev_reference_higher,4);eq("sign eval positive",s.Random.eval_target_higher,4);eq("sign reversals",s.Random.reversal,4);
 eq("sign dev exact",s.Random.hierarchical_dev_mean,"-1/10");eq("sign eval exact",s.Random.hierarchical_eval_mean,"2/5");eq("sign common exact count",s.common_exact_pairs.pairs,2);eq("common unpaired not applicable",s.common_exact_pairs.unpaired_offered_variants,null);
 eq("floor Random pairs",f.Random.pairs,4);eq("floor Cover pairs",f.Cover.pairs,2);eq("floor dev mean",f.Random.hierarchical_dev_mean,"-1/10");eq("floor eval mean",f.Random.hierarchical_eval_mean,"0/1");
 eq("floor reversal",f.Random.reversal,2);eq("floor same",f.Random.same_order,2);eq("floor common",f.common_exact_pairs.pairs,2);eq("floor unpaired",f.Cover.unpaired_offered_variants,12);
 eq("sign complete positive target",s.Random.target_positive_eval,4);eq("sign complete positive ref",s.Random.reference_positive_eval,0);
 function refuse(k,mut){let z=make();mut(z);let e=false;try{run(z,cfg)}catch(err){e=true}eq(k,e,true)}
 refuse("malformed join",z=>{let a=z.diagnosis.M.split("\n");a[1]=a[1].replace(",0,0,-0.1",",0,1,-0.1");z.diagnosis.M=a.join("\n")});
 refuse("bad original winner",z=>{let a=z.jobs.split("\n"),b=a[1].split(",");b[8]="0";a[1]=b.join(",");z.jobs=a.join("\n")});
 refuse("common test mismatch",z=>{let a=z.diagnosis.M.split("\n");a[5]=a[5].replace("-0.1","-0.11");z.diagnosis.M=a.join("\n")});
 refuse("bad grammar",z=>{z.rules=z.rules.replace("0,0,1,0,0,0","0,7,1,0,0,0")});
 return {checks:checks.length,labels:checks,status:"PASS_SYNTHETIC_ONLY"};
}
