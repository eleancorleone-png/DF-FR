// Compose existing C preview response with one independent B fixed read-only endpoint.
// No hosted route/authentication and no mutation.
import {addBReadviewUI,readBObservation,PINS} from './b_readview.mjs';
export async function composePreview(req,baseHtml,cPreviewResponse,cReaders,bReaders,now){
 const u=new URL(req.url);
 if(u.pathname!=='/api/b-observation')return cPreviewResponse(req,u.pathname==='/'&&req.method==='GET'?addBReadviewUI(baseHtml):baseHtml,...cReaders,now);
 const json=(d,status=200)=>new Response(JSON.stringify(d),{status,headers:{'Content-Type':'application/json;charset=utf-8','Cache-Control':'no-store','X-Content-Type-Options':'nosniff'}});
 if(req.method!=='GET')return json({status:'READ_ONLY_PREVIEW_REFUSED'},405);
 const id=u.searchParams.get('source');
 if(!Object.hasOwn(PINS,id)||[...u.searchParams.keys()].length!==1)return json({status:'SOURCE_NOT_SUPPORTED'},400);
 return json(await readBObservation(id,...bReaders,now));
}
