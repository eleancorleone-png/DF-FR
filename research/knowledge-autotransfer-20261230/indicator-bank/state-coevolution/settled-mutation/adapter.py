"""Thin settled-feedback mutation timing adapter over exact V3R1 method, no backdating."""
import ast,hashlib,json,math,re
CORE_SHA="894b54653c65866de023c10a22a04dd5608408f630aec88b0c0eb63bef44e650"
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def dig(x):return hashlib.sha256(canon(x)).hexdigest()
def need(v,m):
 if not v:raise ValueError(m)
def mutation_method(core_source):
 need(type(core_source)is str and hashlib.sha256(core_source.encode()).hexdigest()==CORE_SHA,"CORE_SOURCE_PIN")
 tree=ast.parse(core_source)
 methods=[f for c in tree.body if isinstance(c,ast.ClassDef) and c.name=="StateSession" for f in c.body if isinstance(f,ast.FunctionDef) and f.name=="propose_mutation"]
 need(len(methods)==1,"METHOD_PIN")
 # Reuse original exact mature-context, distinct-origin aggregation and bounded feature-promotion rule.
 # Only augment accepted field set and replace source-row availability equality with already validated later settlement.
 class ExactTwoChanges(ast.NodeTransformer):
  def __init__(self):self.count=[0,0]
  def visit_Set(self,node):
   if {x.value for x in node.elts if isinstance(x,ast.Constant)}=={"snapshot_id","origin_index","available_ms","net","candidate_id"} and len(node.elts)==5:
    self.count[0]+=1;node.elts.extend([ast.Constant("available_mono_ns"),ast.Constant("settlement_id")])
   return self.generic_visit(node)
  def visit_Compare(self,node):
   if ast.unparse(node)=="av == self._rows[j + 2]['available_ms']":
    self.count[1]+=1;node.ops=[ast.Gt()]
   return self.generic_visit(node)
 edit=ExactTwoChanges();out=edit.visit(methods[0]);need(edit.count==[1,1],"EXACT_TWO_METHOD_CHANGES")
 out.name="settled_propose";ctx={"need":need,"dig":dig,"copy":__import__("copy"),"np":__import__("numpy"),"math":math}
 exec(compile(ast.fix_missing_locations(ast.Module(body=[out],type_ignores=[])),"pinned-core-settled-mutation","exec"),ctx)
 return ctx["settled_propose"]
def propose_settled_mutation(session,i,feedback,core_source):
 # Session and feedback are INTERNAL from a verified source receipt and exact Route settlement, not external authority.
 # Source outcome clock and actual settlement computation clock independently validated; no historical timestamp rewrite.
 need(type(i)is int and i in session._records and i==max(session._records),"STATE_NOT_CURRENT")
 cur=session._records[i];need(type(cur.get("decision_mono_ns"))is int and isinstance(cur.get("scope"),dict),"RECEIPT_STATE_REQUIRED")
 need(type(feedback)is list,"FEEDBACK_TYPE");ids=set();origins=set()
 for e in feedback:
  need(type(e)is dict and set(e)=={"snapshot_id","origin_index","available_ms","available_mono_ns","net","candidate_id","settlement_id"},"SETTLED_FIELDS")
  j=e["origin_index"];av=e["available_ms"];mono=e["available_mono_ns"]
  need(type(j)is int and 0<=j<session.n-2 and j in session._records,"ORIGIN_BIND")
  old=session._records[j];w=session.witness(j+2)
  need(old["snapshot_id"]==e["snapshot_id"] and canon(old["scope"])==canon(cur["scope"]),"ORIGIN_STATE_SCOPE")
  need(type(av)is int and type(mono)is int and w["commit_wall_ms"]<av<cur["decision_ms"] and w["commit_mono_ns"]<mono<cur["decision_mono_ns"],"SETTLED_CLOCK")
  need(old["decision_ms"]<w["received_wall_ms"] and old["decision_mono_ns"]<w["received_mono_ns"],"ORIGIN_BEFORE_OUTCOME")
  need(type(e["net"]) in (int,float) and math.isfinite(e["net"]),"NET")
  need(all(type(e[k])is str and re.fullmatch("[0-9a-f]{64}",e[k]) is not None for k in ("candidate_id","settlement_id")),"IDENTITY")
  key=(j,e["candidate_id"]);need(key not in origins and e["settlement_id"] not in ids,"DUP_SETTLED")
  origins.add(key);ids.add(e["settlement_id"])
 # Every original feedback ID now includes actual settlement mono+wall and settlement identity.
 return mutation_method(core_source)(session,i,feedback)
