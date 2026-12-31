"""A single isolated Python process for one batch. Inputs are RGB bytes only."""
import sys, json, os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from vision import SIZE,read
from policy import decide

def restrict(event,args):
    if event.startswith(('socket.','subprocess.','ctypes.','os.exec','os.spawn','os.system','os.fork')) or event=='open':
        raise PermissionError(event)
sys.addaudithook(restrict)
while True:
    image=sys.stdin.buffer.read(SIZE)
    if not image: break
    action,why=decide(read(image))
    print(json.dumps([action,why],ensure_ascii=True),flush=True)
