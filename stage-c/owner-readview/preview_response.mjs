// Isolated preview response adapter. NOT a production Site route or authentication mechanism.
// Caller supplies already-rendered original page and pinned archived readers.
import {addCReadviewUI,readCObservation} from './c_readview.mjs';
const headers={'Content-Type':'application/json;charset=utf-8','Cache-Control':'no-store','X-Content-Type-Options':'nosniff'};
const json=(body,status=200)=>new Response(JSON.stringify(body),{status,headers});
export async function previewResponse(req,baseHtml,readReport,readReceipt,now){
 const u=new URL(req.url);
 if(req.method!=='GET')return json({status:'READ_ONLY_PREVIEW_REFUSED'},405);
 if(u.pathname==='/'&&u.search==='')return new Response(addCReadviewUI(baseHtml),{headers:{...headers,'Content-Type':'text/html;charset=utf-8'}});
 if(u.pathname==='/api/c-observation'&&u.search==='')return json(await readCObservation(readReport,readReceipt,now));
 // Deliberately no A/B/C control, identity or other data route.
 return json({status:'PREVIEW_SOURCE_UNAVAILABLE'},404);
}
