"""Exercise the installed Codex skill scanner over stdio, without starting a turn."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
from guard import restrict_net


def scan(src):
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        project = base/"project"
        name = src.name
        stub = project/".agents/skills"/name
        shutil.copytree(src,stub)
        (project/".git").mkdir()
        user = base/"user"
        user.mkdir()
        home = user/".codex"
        home.mkdir()
        env = {"HOME":str(user),"CODEX_HOME":str(home),"PATH":os.environ["PATH"]}
        (home/"config.toml").write_text(f'[projects."{project}"]\ntrust_level = "trusted"\n')
        host = shutil.which("codex")
        if not host:
            raise RuntimeError("No local Codex CLI")
        version = subprocess.check_output([host,"--version"],env=env,cwd=project,
                          text=True,stderr=subprocess.DEVNULL,preexec_fn=restrict_net).strip()
        msgs = [dict(id=1,method="initialize",params=dict(clientInfo=dict(name="blindlab",version="1.0"))),
                dict(method="initialized"),dict(id=2,method="skills/list",
                        params=dict(cwds=[str(project)],forceReload=True))]
        p = subprocess.Popen([host,"app-server","--stdio"],env=env,cwd=project,stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,preexec_fn=restrict_net,text=True)
        try:
            def request(msg):
                p.stdin.write(json.dumps(msg)+"\n")
                p.stdin.flush()
                if "id" not in msg:
                    return
                for line in p.stdout:
                    data = json.loads(line)
                    if data.get("id")==msg["id"]:
                        if "error" in data:
                            raise ValueError(data["error"])
                        return data["result"]
                raise RuntimeError("host ended early")
            request(msgs[0])
            request(msgs[1])
            result = request(msgs[2])
            for group in result["data"]:
                for skill in group["skills"]:
                    if skill["name"]==name:
                        if Path(skill["path"]).resolve()!=(stub/"SKILL.md").resolve():
                            raise ValueError("skill not from clean installation")
                        return dict(version=version,name=name,scope=skill["scope"],enabled=skill["enabled"],
                                    path=str(Path(skill["path"]).relative_to(project)),
                                    methods=[m["method"] for m in msgs])
            raise ValueError("skill not discovered")
        finally:
            p.terminate()
            try:
                p.wait(timeout=3)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait()


if __name__=="__main__":
    print(json.dumps(scan(Path(sys.argv[1]).resolve())))
