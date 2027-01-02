'''Independent source fence probe. No create, no unlink, no lock adoption.'''
import os,re,stat
from pathlib import Path
def need(x):
 if not x:raise ValueError('HOLD_SOURCE_FENCE')
def absent(root,symbol):
 need(type(symbol)is str and re.fullmatch(r'[A-Z0-9]{1,30}USDT',symbol) is not None and symbol not in ('BTCUSDT','ETHUSDT','SOLUSDT'))
 root=Path(root)/'source-fences';st=root.lstat()
 need(root.resolve()==root and stat.S_ISDIR(st.st_mode) and stat.S_IMODE(st.st_mode)==0o700 and st.st_uid==os.getuid())
 p=root/(symbol+'.lock')
 need(not os.path.lexists(p))
 return p
