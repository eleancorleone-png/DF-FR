import ast,pathlib,hashlib
P=pathlib.Path(__file__).parent
p=P/"parent.py";raw=p.read_bytes()
assert hashlib.sha256(raw).hexdigest()=="d9c2104b7f019dc7cdd070227a2e103eac977d5055764aef58251506eed9913a"
text=raw.decode();tree=ast.parse(text)
function_names={"need","canonical","digest","sha","validate_ast","evaluate","contentid"}
assignments={"PRIM","TERMS"}
chunks=[]
for node in tree.body:
    if isinstance(node,ast.FunctionDef) and node.name in function_names:
        chunks.append(ast.get_source_segment(text,node));function_names.remove(node.name)
    elif isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name) and node.targets[0].id in assignments:
        name=node.targets[0].id;assert isinstance(ast.literal_eval(node.value),dict)
        chunks.append(ast.get_source_segment(text,node));assignments.remove(name)
assert not function_names and not assignments
out="from decimal import Decimal as D\nimport hashlib,json\nGRAMMAR='M12_S0_TYPED_BOOL_V1'\n"+"\n\n".join(chunks)+"\n"
(P/"bounded_ast.py").write_text(out)
print(hashlib.sha256(out.encode()).hexdigest())
