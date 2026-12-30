import os,signal,sys,time
m=sys.argv[1]
if m=='ok':sys.exit(0)
if m=='bad':sys.exit(17)
if m=='signal':os.kill(os.getpid(),signal.SIGTERM)
if m=='crash':os._exit(23)
if m=='timeout':time.sleep(30)
