"""Trusted Supervisor. Never imported by the RGB driver."""
from pathlib import Path
from math import atan2, isfinite
import hashlib
import json
import struct
import subprocess
import sys
import traceback
import numpy as np
from controller import Supervisor

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from road import Judge, require


def evaluate(sim, child, rgb, actions, ticks):
    scene=json.loads((HERE/"scene.json").read_text())
    judge=Judge(scene)
    car=sim.getSelf()
    post={sim.getFromDef(f"P{i}").getId():i for i in range(len(scene["posts"]))}
    poles=[sim.getFromDef(f"P{i}") for i in range(len(post))]
    floor=sim.getFromDef("FLOOR").getId()
    camera=sim.getDevice("front")
    motors=[sim.getDevice(m) for m in ("left","right")]
    for m in motors:
        m.setPosition(float("inf"))
        m.setVelocity(0.)
    camera.enable(100)
    require(sim.step(400)!=-1,"settle")
    require(camera.getSamplingPeriod()==100 and sim.getBasicTimeStep()==20,"period")
    child.stdin.write(b"R")
    child.stdin.flush()
    require(child.stdout.read(1)==b"K","start")

    def sample(n):
        mat=car.getOrientation()
        x,y,z=car.getPosition()
        pose=(x,y,atan2(mat[3],mat[0]))
        # IDs on car points are parts of the car. Query the fixed posts
        # directly. There is exactly one dynamic assembly in this world.
        points=car.getContactPoints(True)
        ids=sorted({p.node_id for p in points})
        hits=[[i,p.node_id,*p.point] for i,node in enumerate(poles)
              for p in node.getContactPoints(True)]
        native=sorted({hit[0] for hit in hits})
        above=[[p.node_id,*p.point] for p in points if p.point[2]>.002]
        require(all(map(isfinite,pose)),"pose")
        status,geom=judge.tick(pose,native,n)
        print(json.dumps([n,sim.getTime(),*pose,z,ids,native,geom,judge.count,status,hits,above]),file=ticks)
        return status

    require(not sample(0),"initial")
    for i in range(600):
        bgra=np.frombuffer(camera.getImage(),dtype=np.uint8).reshape(120,160,4)
        buf=bgra[:,:,2::-1].tobytes()
        rgb.write(buf)
        child.stdin.write(b"I"+buf)
        child.stdin.flush()
        l,r,seconds=struct.unpack("ddd",child.stdout.read(24))
        require(max(abs(l),abs(r))<=11 and isfinite(l+r),"speed")
        for m,v in zip(motors,(l,r)):
            m.setVelocity(v)
        print(json.dumps([i,sim.getTime(),l,r,*[m.getVelocity() for m in motors],
                          hashlib.sha256(bgra[:,:,:3].tobytes()).hexdigest(),seconds]),file=actions)
        for k in range(1,6):
            n=i*5+k
            require(sim.step(20)!=-1,"step")
            status=sample(n)
            if status:
                return dict(status=status,frames=i+1,step=n,gates=judge.count,post=post,floor=floor)
    raise ValueError("no result")


def run():
    with (HERE/"driver.log").open("wb") as err, (HERE/"rgb.raw").open("wb") as rgb, \
         (HERE/"actions.jsonl").open("w") as actions, (HERE/"ticks.jsonl").open("w") as ticks:
        with subprocess.Popen([sys.executable,"-IB","execute.py","driver.py"],cwd=HERE/"private",
                              env={},stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=err) as child:
            result=evaluate(sim,child,rgb,actions,ticks)
            child.stdin.close()
            require(child.wait(timeout=4)==0,"exit")
    (HERE/"score.json").write_text(json.dumps(result))


sim=Supervisor()
try:
    run()
except BaseException:
    (HERE/"failure.log").write_text(traceback.format_exc())
    sim.simulationQuit(1)
else:
    sim.simulationQuit(0)
