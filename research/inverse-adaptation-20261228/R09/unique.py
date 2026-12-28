from pathlib import Path
import os
src=Path('run.py').read_text().replace('seen=set();pool=[]','seen=set();pool=[];behaviors=set()')
i=src.index('        idx=next(');j=src.index('        z,h=net(w,train)',i)
src=src[:i]+'''        for i in ids:
            idx=int(i)
            if idx in seen:continue
            w=weight(X,grid[idx],typ)
            key=digest(w)
            if key not in behaviors:
                behaviors.add(key);seen.add(idx);break
        else:raise ValueError('no novel path')
'''+src[j:]
# Inputs remain one level above the main run directory
os.chdir('unique')
exec(compile(src.replace('../','../../'),'novel_paths','exec'))
assert all(row[4]==48 for row in jobs)
