import sys,json; sys.path.insert(0,"cache/ref"); from mbmodel import *
o={"sin":SIN[:5120],"objects":{}}
for n,r in zip("box ship star fan cylinder".split(),rec[1:]):
    p,e=obj(r["obj"]); o["objects"][n]=dict(points=p,lines=e,first=r["sang"],step=r["step"])
import lzma; open("data/blur/blur.xz","wb").write(lzma.compress(json.dumps(o,separators=(",",":")).encode(),preset=9))
