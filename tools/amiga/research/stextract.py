import sys,io,contextlib; sys.path.insert(0,"cache/ref")
with contextlib.redirect_stdout(io.StringIO()): from stmodel2 import *
import json,lzma
ch=open("cache/ref/st_17200_0.ram","rb").read(); P=[(x+180,y,z) for x,y,z in pts(R(16761))]
cam=[(k["a"],k["dist"]) for k in C[:213]]
json_=dict(points=P,at=16761,box=BOX,faces=F,cams=cam,cam0=16900,sin=[W(M,0x6183a+2*i) for i in range(0,1300)],cos=[W(M,0x61dda+2*i) for i in range(0,1300)],
  field=[tuple(W(ch,0x34fb8+6*i+2*k) for k in range(3)) for i in range(177)])
open("data/stars/stars.xz","wb").write(lzma.compress(json.dumps(json_,separators=(",",":")).encode(),preset=9))
print("dist",min(d for _,d in cam),max(d for _,d in cam),"angles",min(min(a) for a,_ in cam),max(max(a) for a,_ in cam),cam[62:70],cam[-2:])
