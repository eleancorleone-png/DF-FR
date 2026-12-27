// Pure synthetic qualification-contract check. No network, provider parser, files or clock I/O.
const date="2026-12-29", isin="DE0005933931", mic="XETR", currency="EUR";
const slots=["09:00","09:20","09:40","09:59"];
const minute=s=>Date.parse(date+"T"+s+":00Z");
function assess(x){
  if(!slots.includes(x.slot)||x.isin!==isin||x.mic!==mic||x.currency!==currency||
     !["XETRA_PRE","XETRA_POST"].includes(x.lane))return "SCOPE_REJECT";
  if(x.permission!==true||x.fieldsConfirmed!==true||x.filenameBinding!==true)
    return "HOLD_SCHEMA_OR_PERMISSION";
  if(![x.event,x.publication,x.listSeen,x.start,x.received,x.parsed,x.monoElapsed].every(Number.isFinite))
    return "HOLD_UNKNOWN_TIME";
  const m=minute(x.slot);
  if(x.event>x.publication||x.publication<m||x.publication>=m+60000||
     x.listSeen<m+960000||x.start<x.listSeen||x.received<x.start||
     x.received>=m+1200000||x.received<x.publication+900000||
     x.parsed<x.received)return "TIME_REJECT";
  if(x.monoElapsed<0||Math.abs(x.received-x.start-x.monoElapsed)>2000)return "HOLD_CLOCK";
  if(x.conflict===true||x.correction===true)return "HOLD_CONFLICT_OR_CORRECTION";
  if(x.duplicate===true)return "DUPLICATE_NO_UPDATE";
  if(x.lane==="XETRA_PRE"&&(![x.bid,x.ask,x.bidSize,x.askSize].every(Number.isSafeInteger)||
     !(x.bid>0&&x.ask>=x.bid&&x.bidSize>0&&x.askSize>0)))return "HOLD_INVALID_BBO";
  return "SCOPED_DELAYED_OBSERVATION_ONLY";
}
function test(){
  const m=minute("09:00"),b={slot:"09:00",isin,mic,currency,lane:"XETRA_PRE",
    permission:true,fieldsConfirmed:true,filenameBinding:true,
    event:m+1000,publication:m+2000,listSeen:m+960000,start:m+961000,
    received:m+962000,parsed:m+962001,monoElapsed:1000,bid:10000,ask:10002,bidSize:10,askSize:12};
  const cases=[
    ["synthetic valid pre",{},"SCOPED_DELAYED_OBSERVATION_ONLY"],
    ["synthetic deferred post",{lane:"XETRA_POST",event:m-3600000,bid:null},"SCOPED_DELAYED_OBSERVATION_ONLY"],
    ["missing publication",{publication:null},"HOLD_UNKNOWN_TIME"],
    ["missing event",{event:null},"HOLD_UNKNOWN_TIME"],
    ["wrong instrument",{isin:"DUMMY"},"SCOPE_REJECT"],["wrong MIC",{mic:"DUMMY"},"SCOPE_REJECT"],
    ["wrong currency",{currency:"USD"},"SCOPE_REJECT"],["wrong lane",{lane:"DUMMY"},"SCOPE_REJECT"],
    ["wrong minute",{slot:"09:01"},"SCOPE_REJECT"],
    ["no permission",{permission:false},"HOLD_SCHEMA_OR_PERMISSION"],
    ["unknown fields",{fieldsConfirmed:false},"HOLD_SCHEMA_OR_PERMISSION"],
    ["unbound filename",{filenameBinding:false},"HOLD_SCHEMA_OR_PERMISSION"],
    ["event after publication",{event:m+3000},"TIME_REJECT"],
    ["wrong publication minute",{publication:m+60000},"TIME_REJECT"],
    ["early listing",{listSeen:m+959999},"TIME_REJECT"],
    ["request before observed listing",{start:m+959999},"TIME_REJECT"],
    ["received before request",{received:m+960999},"TIME_REJECT"],
    ["late completion",{received:m+1200000,parsed:m+1200001},"TIME_REJECT"],
    ["parsed before receipt",{parsed:m+961999},"TIME_REJECT"],
    ["clock discrepancy",{monoElapsed:3001},"HOLD_CLOCK"],
    ["duplicate",{duplicate:true},"DUPLICATE_NO_UPDATE"],
    ["conflict",{conflict:true},"HOLD_CONFLICT_OR_CORRECTION"],
    ["correction",{correction:true},"HOLD_CONFLICT_OR_CORRECTION"],
    ["crossed",{bid:10003},"HOLD_INVALID_BBO"],
    ["zero depth",{bidSize:0},"HOLD_INVALID_BBO"]
  ];
  const results=cases.map(([test,patch,expected])=>({test,expected,observed:assess({...b,...patch})}));
  const numerator=20000*(b.ask-b.bid), denominator=b.ask+b.bid;
  const ledger={initial_cash_minor:1000000,final_cash_minor:1000000,eligible:0,positions:0,submitted:0,filled:0,fees_minor:0,real_orders:0};
  if(results.some(c=>c.expected!==c.observed)||numerator!==40000||denominator!==20002||
     ledger.initial_cash_minor!==ledger.final_cash_minor)throw new Error("SYNTHETIC_CONTRACT_FAILURE");
  return {scope:"Pure synthetic contract gate; no provider schema, file fetching, historical data, account or actual observation validation",cases:results,passed:results.length,spread_rational:{numerator,denominator},ledger,real_market_requests:0,real_orders:0};
}

console.log(JSON.stringify(test(),null,2));
