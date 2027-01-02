"""Only validated numbers can enter the pinned Webots template."""
from road import samples, station, validate


def fmt(x):
    return format(float(x),".15g")


def values(xs):
    return " ".join(map(fmt,xs))


def ribbon(seg, start, end, center, width, z, color):
    coords=[]
    indices=[]
    for u in samples(seg,start,end):
        i=len(coords)
        if i:
            indices.extend([i-2,i,i+1,-1, i-2,i+1,i-1,-1])
        for d in (center-width/2,center+width/2):
            x,y,_=station(seg,u,d)
            coords.append(values((x,y,z)))
    return ("Shape { appearance PBRAppearance { baseColor "+values(color)+
            " metalness 0 roughness 1 } geometry IndexedFaceSet { coord Coordinate { point [\n"+
            "\n".join(coords)+"\n] } coordIndex [ "+" ".join(map(str,indices))+" ] } }")


def compile_world(template, s, control=False):
    total=validate(s, corridor=not control)
    seg=s["segments"]
    base=template.replace("1 intensity 1.7 cast","1 intensity "+fmt(s["sun"])+" cast")
    base=base.replace(".32 .43 .29",values(s["verge"]))
    base=base.replace("translation 0 0 0.058","translation 0 "+fmt(s["offset"])+
                      " 0.058\n  rotation 0 0 1 "+fmt(s["yaw"]))
    width=s["width"]
    parts=[base,ribbon(seg,-1,total+1,0,width,.001,s["road"])]
    for sign in (-1,1):
        parts.append(ribbon(seg,-1,total+1,sign*(width-.035)/2,.035,.002,s["edge"]))
    for a,b,d,w in s["paint"]:
        parts.append(ribbon(seg,a,b,d,w,.002,s["edge"]))
    for i,(u,d,r) in enumerate(s["posts"]):
        x,y,_=station(seg,u,d)
        shape="Cylinder { radius "+fmt(r)+" height 0.2 subdivision 48 }"
        parts.append('DEF P%d Solid { name "post%d" translation '%(i,i)+values((x,y,.1))+
                     " locked TRUE children [ Shape { appearance PBRAppearance { baseColor 1 .16 .025 "
                     "metalness 0 roughness 1 } geometry "+shape+" } ] boundingObject "+shape+" }")
    return "\n".join(parts)+"\n"
