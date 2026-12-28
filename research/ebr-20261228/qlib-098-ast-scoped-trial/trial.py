import ast, hashlib, json, sys, types, operator, re, tokenize, io, keyword, importlib.util, time, resource
from datetime import datetime, timedelta, timezone
# Source-only audit: approved fixed MIT parser; no evaluation or generated code.
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(raw):return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
def require(ok,reason):
    if not ok: raise AssertionError(reason)
def module(name):
    m=types.ModuleType(name);sys.modules[name]=m;return m
def extract(src,names):
    tree=ast.parse(src);out=[]
    lines=src.splitlines(True)
    for name in names:
        node=next(n for n in tree.body if isinstance(n,(ast.FunctionDef, ast.Assign)) and (getattr(n,"name",None)==name or isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id==name for x in n.targets)))
        out.append("".join(lines[node.lineno-1:node.end_lineno]))
    return "\n".join(out)
def literal_int(n):
    if isinstance(n,ast.Constant) and type(n.value) is int:return n.value
    if isinstance(n,ast.UnaryOp) and isinstance(n.op,ast.USub) and isinstance(n.operand,ast.Constant) and type(n.operand.value) is int:return -n.operand.value
    raise ValueError("NON_LITERAL_PERIOD")
def support(n):
    if isinstance(n,ast.Constant) and type(n.value) in (int,float): return (0,0,False)
    if isinstance(n,ast.BinOp) and isinstance(n.op,(ast.Add,ast.Sub,ast.Mult,ast.Div)):
        a,b=support(n.left),support(n.right);return (min(a[0],b[0]),max(a[1],b[1]),a[2] or b[2])
    if not isinstance(n,ast.Call) or n.keywords or not isinstance(n.func,ast.Attribute) or not isinstance(n.func.value,ast.Name) or n.func.value.id!="Operators":raise ValueError("UNSUPPORTED_CAUSAL_FORM")
    op=n.func.attr
    if op=="Feature":
        if len(n.args)!=1 or not isinstance(n.args[0],ast.Constant) or n.args[0].value not in ("close","volume","open","high","low"):raise ValueError("UNKNOWN_FIELD")
        return (0,0,True)
    if op in ("Ref","Mean","Std") and len(n.args)==2:
        lo,hi,seen=support(n.args[0]);k=literal_int(n.args[1])
        if op=="Ref":
            if k==0 or abs(k)>60:raise ValueError("UNSUPPORTED_PERIOD")
            return (lo-k,hi-k,seen)
        if not 2<=k<=60:raise ValueError("UNSUPPORTED_PERIOD")
        return (lo-k+1,hi,seen)
    raise ValueError("UNSUPPORTED_CAUSAL_OPERATOR")
def decision(tree,role,available_at,event_at,decision_at):
    lo,hi,seen=support(tree.body)
    if not seen:raise ValueError("NO_OBSERVATION")
    if role=="label":
        if hi<=0:raise ValueError("LABEL_NOT_FUTURE")
        return {"status":"LABEL_OFFLINE_ONLY","support":[lo,hi]}
    if role!="feature":raise ValueError("UNKNOWN_ROLE")
    if hi>0:raise ValueError("FUTURE_OBSERVATION")
    if available_at is None or event_at is None or available_at<event_at or available_at>decision_at:raise ValueError("OBSERVATION_NOT_AVAILABLE")
    return {"status":"FEATURE_SCOPED_ADMITTED","support":[lo,hi]}
def main(bundle,protocol):
    start=time.monotonic();cpu=time.process_time()
    actual={}
    for k,v in bundle.items():
        raw=v.encode(); require(git(raw)==protocol["source_blobs"][k],"GIT_BLOB_MISMATCH");actual[k]={"git":git(raw),"sha256":sha(raw),"bytes":len(raw)}
    dependencies={k:importlib.util.find_spec(k) is not None for k in ["qlib","redis","ruamel","setuptools_scm","numpy","pandas"]}
    if dependencies["qlib"]:raise AssertionError("unexpected installed Qlib; do not shadow")
    # No operator evaluator. Stub only registry name lookup and abstract type required by parser import.
    q=module("qlib");q.__path__=[]
    u=module("qlib.utils");u.__path__=[]
    u.__dict__.update(re=re,tokenize=tokenize,StringIO=io.StringIO,iskeyword=keyword.iskeyword)
    exactutils=extract(bundle["utils_init.py"],["_field_tokens","parse_field"])
    exec(compile(exactutils,"official-utils-selected-functions","exec"),u.__dict__)
    mod=module("qlib.utils.mod")
    exactguide=extract(bundle["mod.py"],["CONFIG_MIGRATION_GUIDE"])
    exec(compile(exactguide,"official-mod-guide-assignment","exec"),mod.__dict__)
    data=module("qlib.data");data.__path__=[]
    base=module("qlib.data.base")
    class Expression: pass
    base.Expression=Expression
    ops=module("qlib.data.ops"); calls=[]
    def not_evaluated(*args,**kwargs):
        calls.append("unexpected");raise AssertionError("OPERATOR_EVALUATION_FORBIDDEN")
    class Operators:
        @staticmethod
        def get_operator(name):
            if name not in protocol["registry_double_names"]:raise AttributeError(name)
            return not_evaluated
    ops.Operators=Operators
    parser=module("qlib.data.expression_parser")
    exec(compile(bundle["expression_parser.py"],"official-expression_parser.py","exec"),parser.__dict__)
    result=[]
    now=datetime(2025,2,3,21,tzinfo=timezone.utc)
    for t in protocol["cases"]:
        e=t["expression"];stage="NORMALIZE";norm=None;reason=None;got=None
        try:
            norm=u.parse_field(e);tree=ast.parse(norm.strip(),mode="eval")
            stage="OFFICIAL_AST_VALIDATE";parser._validate(tree)
            stage="DF_FR_CAUSAL_ADAPTER"
            avail=None if t["availability"] is None else now+timedelta(seconds=t["availability"])
            got=decision(tree,t["role"],avail,now-timedelta(seconds=60),now)
            status=got["status"]
        except parser.ExpressionSyntaxError as exc:
            status="QLIB_SYNTAX_REJECT";reason=type(exc).__name__
        except (SyntaxError,tokenize.TokenError) as exc:
            status="QLIB_NORMALIZE_OR_PARSE_REJECT";reason=type(exc).__name__
        except ValueError as exc:
            status=str(exc);reason=type(exc).__name__
        require(status==t["expected"],t["id"]+":"+status)
        if got and "support" in t:require(got["support"]==t["support"],t["id"]+":support")
        result.append({"id":t["id"],"normalized":norm,"stage":stage,"status":status,"reason":reason,"result":got})
    require(not calls,"operator eval")
    print(json.dumps({"status":"PASS_SCOPED_ORIGINAL_AST_VALIDATOR_WITH_EXPLICIT_TEST_DOUBLES_AND_DF_FR_GUARD","source_commit":protocol["source_commit"],"protocol_sha256":sha(json.dumps(protocol,sort_keys=True,separators=(",",":")).encode()),"source_files":actual,"extracts":{"utils_functions_sha256":sha(exactutils.encode()),"migration_guide_sha256":sha(exactguide.encode())},"actual_environment":{"python":sys.version,"dependencies_before_test":dependencies},"scope":{"full_qlib_import":False,"operator_compute":0,"llm_calls":0,"data_downloads":0,"market_rows":0,"real_orders":0,"new_financial_result":False},"checks":result,"count":len(result),"wall_s":time.monotonic()-start,"cpu_s":time.process_time()-cpu,"peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},sort_keys=True))
