"""Create a neutral one-account launcher in a new external directory."""
import os
from pathlib import Path
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from pairs import handout, persist, frozen


def create(pool,k,vm,src):
    frozen()
    d=Path(tempfile.mkdtemp(prefix="desk-",dir="/tmp"))
    (pool/k).write_text(str(d))
    conf=dict(k=k,vm=str(vm),src=str(src),queue=str(pool/"resource.lock"))
    persist(d/"config.json",conf)
    persist(d/"packet.json",handout(k))
    args=[sys.executable,"-IB",str(HERE/"pairs.py"),str(d)]
    env={k:os.environ[k] for k in ("PATH","LD_LIBRARY_PATH","WEBOTS_BIN")}
    (d/"enter.py").write_text("import os\nos.chdir("+repr(str(d))+")\nos.execve("+
             repr(args[0])+","+repr(args)+","+repr(env)+")\n")
    invitation="""独立角色，不继承也不查任何历史、任务库或记忆。只准用 functions.exec 里的 tools.exec_command 运行以下入口，打印 output。此后只有标准输入可以变化。设置 yield_time_ms:30000，运行未结束用 tools.write_stdin 空输入等到结束。禁止其他命令、工具、查看其他目录、联网或委派。任务和预算见 brief。
python3 -ISB """+str(d)+"""/enter.py <<'END'
print(open("brief").read())
END"""
    (d/"invitation").write_text(invitation)
    print(d)


if __name__=="__main__":
    pool,vm,src=map(lambda p:Path(p).resolve(),sys.argv[1:])
    for k in "GV":
        if (pool/k).exists():
            raise FileExistsError(k)
        create(pool,k,vm,src)
