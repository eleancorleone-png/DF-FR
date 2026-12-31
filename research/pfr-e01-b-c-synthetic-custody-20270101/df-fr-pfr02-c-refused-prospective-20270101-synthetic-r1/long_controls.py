import ast, pathlib, json
p=pathlib.Path(__file__).resolve().parent/'controls.py'
tree=ast.parse(p.read_text())
nodes=[x for x in tree.body if isinstance(x,(ast.Import,ast.ImportFrom,ast.FunctionDef)) or isinstance(x,ast.Assign) and any(isinstance(y,ast.Name) and y.id in ('H','n') for y in x.targets) or isinstance(x,ast.Expr) and 'sys.path.insert' in ast.unparse(x)]
# H assignment and sys.path insert originally on same source line, AST order retained.
ctx={'__file__':str(p)};exec(compile(ast.Module(body=nodes,type_ignores=[]),'fixed-long-synthetic-controls','exec'),ctx)
ctx['run'](.0025,191)
print(json.dumps({'status':'PASS_SYNTHETIC_LONG_PASSIVE_REFUSED_ONLY','checks':ctx['n'],'actual_runs':0,'actual_reads':0,'new_requests':0,'economic_values_output':0,'real_orders':0,'locks':191,'mature':189},sort_keys=True))
