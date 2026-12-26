import sys; sys.path.insert(0,"cache/ref"); from mbobj import *
sar=lambda v,n:v>>n; s16=lambda v:(v+32768&65535)-32768
def r15(v): return s16((v+0x4000)*2>>16)
def matrix(a):
    out=[]; q=lambda x:(SIN[((x+0x800)&0x1ffe)//2],SIN[(x&0x1ffe)//2])
    for d0,d1,d2 in ((0x4000,0,0),(0,0x4000,0),(0,0,0x4000)):
        c,s=q(a[0]); d1,d2=r15(c*d1-s*d2),r15(s*d1+c*d2)
        c,s=q(a[1]); d0,d2=r15(c*d0-s*d2),r15(s*d0+c*d2)      # (which sign: tried below)
        c,s=q(a[2]); d0,d1=r15(c*d0-s*d1),r15(s*d0+c*d1)
        out.append((d0,d1,d2))
    return out
def points(p,a):
    m=matrix(a); o=[]
    for v in p:
        x,y,z=(sum(v[i]*m[i][j] for i in range(3))>>16 for j in range(3)); d=0x320-z
        o.append((int(x*0x320/d)>>2,int(y*0x320/d)>>2))
    return o
if __name__=="__main__":
    import numpy as np
    for r in rec: print({k:(hex(v) if k in("obj","nxt") else v) for k,v in r.items()})
    for r in rec[1:]: p,e=obj(r["obj"]); print(hex(r["obj"]),len(p),"points",len(e),"lines")
    a=(0x5e8,0x1a6c,0x7e0); print([tuple(hex(v&65535) for v in q) for q in matrix(a)],"want 00b8 1d4a c71a / e7b7 34c4 1adc / 3b34 154b 0bb5"); print(points(obj(0xC794A4)[0],a),"want -29,-84 -88,2 -54,39 -19,-25 74,-55 40,52 25,72 49,-2")
