"""Reproduce a decision-process initialization error without modifying any worker or candidate."""
import collections
import ctypes
import functools
import itertools
import json
import math
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
policy = here/"runs38/S1/source/C2/policy.py"
code = compile(policy.read_bytes(),"<policy>","exec")
imports = []


def observe(event,args):
    if event=="import":
        imports.append(args[0])
    if event=="open" or event.startswith(("socket.","subprocess.","ctypes.","os.")):
        raise PermissionError(event)


if __name__=="__main__":
    sys.addaudithook(observe)
    try:
        exec(code,{"__name__":"policy"})
    except Exception as e:
        tb = e.__traceback__
        while tb and tb.tb_frame.f_code.co_filename!="<policy>":
            tb = tb.tb_next
        print(json.dumps(dict(imports=imports,operation=str(e),line=tb.tb_lineno if tb else None,
                              error=type(e).__name__,python=sys.version.split()[0])))
    else:
        print(json.dumps(dict(imports=imports,error=None,python=sys.version.split()[0])))
