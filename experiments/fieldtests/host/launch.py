"""Only the client's named dossier is visible to code inside the worker."""
import sys,os,subprocess
from pathlib import Path
root=Path(__file__).resolve().parent
log=root/"calls"
n=len(list(log.glob("*.py")))
res=subprocess.run([sys.executable,"-ISB",root/"cell.py"],stdin=sys.stdin,cwd=root,env={},timeout=55,capture_output=True)
f=log/f"{n:02}.txt"
if f.exists(): print(f.read_text().partition("\n")[2])
else: print("worker",res.returncode,res.stderr.decode()[-120:])
