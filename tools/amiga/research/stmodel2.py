import sys; sys.path.insert(0,"cache/ref"); from stmodel import *
v=np.load("cache/ref/st.npy",mmap_mode="r"); OX,OY=12,15
M=R(16761); L=lambda m,a:struct.unpack(">i",m[a:a+4])[0]
BOX=[tuple(W(M,0x6c60a+6*i+2*k) for k in range(3)) for i in range(8)]
F=[]; a=0x6c5c0
while W(M,a)!=0x456e:
    f=[]
    while W(M,a)!=-1: f.append(W(M,a)); a+=2
    F.append(f); a+=2
print("box",BOX,"faces",F)
# camera, frame by frame, from the state in memory at 16900
def cams(f0):
    m=R(f0); s=dict(a=[L(m,0x6c94c+4*i) for i in range(3)],v=L(m,0x6c3c2),dv=W(m,0x6c3c6),dist=W(m,0x6c156),n=W(m,0x6c3ba),w=W(m,0x6c3bc),e=W(m,0x6c3be),ph=W(m,0x6c3c0),ink=W(m,0x44f72)&0xFFFF,end=0)
    while True:
        yield dict(s,a=[q>>16 for q in s["a"]])
        s["n"]-=1
        if s["n"]>=0: continue
        s["w"]-=1
        if s["w"]: continue
        s["w"]=1
        if s["e"]:
            if s["ink"]==0x999: s["end"]=1
            else: s["ink"]-=0x222
            continue
        if s["ph"]==0:
            if s["v"]==0x10000: s["ph"]=0xFF00
            else: s["v"]-=0x800; s["a"][1]+=s["v"]; s["a"][0]+=2*s["v"]
        else:
            if s["ph"]!=2: s["v"]=0x40000; s["dv"]=-90; s["ph"]=2
            if s["v"]==0xF000: s["e"]=1; s["a"][2]+=0x20000; continue
            s["v"]-=0x1000; q=s["v"]; s["a"][1]+=2*q; s["a"][0]+=q; s["a"][2]+=2*q-0x6650
        if s["dv"]: s["dv"]-=1; s["dist"]+=s["dv"]
def check(f0,n):
    c=cams(f0); out=[]
    for i in range(n):
        out.append(next(c))
    return out
C=check(16900,240)
for f in (17000,17100):
    m=R(f); k=C[f-16900]; print(f,"camera: model",k["a"],k["dist"],k["ph"],"memory",[L(m,0x6c94c+4*i)>>16 for i in range(3)],W(m,0x6c156),W(m,0x6c3c0),k["v"]==L(m,0x6c3c2))
print("first turn",next(i for i,k in enumerate(C) if k["a"]!=C[0]["a"])+16900,"box ends",[i+16900 for i,k in enumerate(C) if k["e"]][:1],[i+16900 for i,k in enumerate(C) if k["end"]][:1])
def visible(q):
    e=set()
    for f in F:
        (x0,y0),(x1,y1),(x2,y2)=q[f[0]],q[f[1]],q[f[2]]
        if (x0-x1)*(y2-y1)*0+((y0-y1)*(x1-x2)-0)>=0*0 and True:
            pass
        d1,d0=x0-x1,y0-y1; d3,d4=x1-x2,y1-y2
        if d0*d3>=d4*d1: e|={tuple(sorted(p)) for p in zip(f,f[1:])}
    return e
def lit(f):
    g=v[f+1-16600]; return {(x-OX,y-OY) for y,x in zip(*np.where(g!=0))}
for f in (16985,17000,17020,17050,17080,17100):
    k=C[f-16900]; q=project(BOX,k["a"],k["dist"]); best=[]
    for df in (-3,-2,-1,0,1,2):
        s=lit(f+df); e=visible(q); n=h=0
        for a,b in e:
            (x0,y0),(x1,y1)=q[a],q[b]; N=max(abs(x1-x0),abs(y1-y0),1)
            for i in range(N+1):
                x,y=round(x0+(x1-x0)*i/N),round(y0+(y1-y0)*i/N)
                if 1<=x<319 and 1<=y<255: n+=1; h+=any((x,y+d) in s or (x+d,y) in s for d in (-1,0,1))
        best.append((round(h/max(n,1),3),df,len(e)))
    print(f,q,max(best))
ends=[i+16900 for i,k in enumerate(C) if k["end"]][:1]; print("ends",ends)
# extent of the box and stars on screen, frame by frame: how much there is to draw
P=[pts(R(16900))]; import collections
mem=back=None
pp=[(x+180,y,z) for x,y,z in P[0]]; tot=[]
for i,k in enumerate(C[:215]):
    q=project(pp,k["a"],k["dist"]); on=sum(1 for t in q if t and 0<=t[0]<320 and 0<=t[1]<256)
    if i>=66:
        b=project(BOX,k["a"],k["dist"]); e=visible(b); px=0
        for a_,b_ in e:
            (x0,y0),(x1,y1)=b[a_],b[b_]; N=max(abs(x1-x0),abs(y1-y0),1); px+=sum(1 for j in range(N+1) if 0<=x0+(x1-x0)*j/N<320 and 0<=y0+(y1-y0)*j/N<256)
        tot.append((16900+i,on,len(e),px))
    pp=[((x if x>=-4000 else 4000)-180,y,z) for x,y,z in pp]
print([t for t in tot[::8]]); print("pixels max",max(t[3] for t in tot),"mean",sum(t[3] for t in tot)//len(tot))
