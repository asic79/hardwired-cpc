"""glenz model: 8-bit maths as the Z80 will do it, cost, pictures"""
import sys,struct,math,numpy as np
D=open("cache/ref/st/08000_c00000.ram","rb").read(); rec=np.load("cache/ref/glzshown.npz")["s"]
W=lambda a:struct.unpack(">h",D[a:a+2])[0]
FACES=[]; a=0x693cc; n=W(a)+1; a+=2
for _ in range(n): FACES.append(tuple(W(a+2*i) for i in range(7))); a+=14
EDGES=[(W(0x6921c+6*i+2)//4,W(0x6921c+6*i+4)//4) for i in range(72)]
F=[((f[1]//4,f[0]//4,f[2]//4),f[3],tuple(e//6 for e in f[4:])) for f in FACES]   # vertices, type, edges
SH=[(0,)*8,(-1500,-1061,1061,0,1500,1060,1060,1499),(-1555,-1116,1060,-55,625,1005,227,1554),(-1500,-643,1061,0,1500,621,1061,1499),(-363,-362,1497,29,1500,362,1497,340),(0,)*8]
PAR=[None,(6,3),(8,4),(8,4),(7,2),(8,3)]
s8=lambda v:(v+128&255)-128
T=[min(127,round((i-128)**2/128)) for i in range(256)]            # biased
def mul(a,c):                                  # signed /128, 15 NOPs
    b1=((a+128)+(c+128))>>1; b2=(a-c)>>1
    return s8(T[b1]-round(b2*b2/128) if abs(b2)<128 else 0)
SIN=[round(127*math.sin(i*2*math.pi/256)) for i in range(256)]
def params(n):
    """the springs: r = what is left of the way from the last shape to this one"""
    i=min(1+n//250,5); k=n-250*(i-1); a,b=PAR[i]; r=1<<16; v=0
    for _ in range(k+1): v+=(-r)>>a; r+=v; v-=v>>b
    return i,r/65536
def corners(n,a1,a2,K,cx,cy,SC=127/1790):
    i,r=params(n); r7=max(-128,min(127,round(r*127)))
    P=[]
    for t,u in zip(SH[i],SH[i-1]):
        t=round(t*SC); u=round(u*SC); d=u-t
        z=t+(2*mul(int(d/2),r7) if abs(d)>127 else mul(d,r7)); assert -128<z<128,(n,z,t,d); P.append(z)
    x0,x1,r1,x2,r2,x3,r3,x4=P
    q=lambda a:round(a/2*256/720)&255
    a1=q(a1);a2=q(a2); s,c=SIN[a2],SIN[a2+64&255]; S,C=SIN[a1],SIN[a1+64&255]
    A=(mul(c,C),s,-mul(c,S)); U=(mul(s,C),-c,-mul(s,S)); w=(S,0,C)
    cl=lambda v:max(-127,min(127,v)); h=lambda v:v>>1; t=lambda v:mul(v,110)
    Dj=[tuple(-u for u in U),tuple(cl(-t(u)-h(v)) for u,v in zip(U,w)),tuple(cl(-h(u)-t(v)) for u,v in zip(U,w)),tuple(-v for v in w),
        tuple(cl(h(u)-t(v)) for u,v in zip(U,w)),tuple(cl(t(u)-h(v)) for u,v in zip(U,w))]
    cl=lambda v:max(-127,min(127,v))
    V=[tuple(mul(x0,a) for a in A)]
    def ring(x,r,js):
        O=tuple(mul(x,a) for a in A); R={}
        for j in js:
            k=j%6
            if k not in R: R[k]=tuple(mul(r,cl(d)) for d in Dj[k])
            sg=1 if j<6 else -1; V.append(tuple(cl(o+sg*z) for o,z in zip(O,R[k])))
    ring(x1,r1,[0,2,4,6,8,10]); ring(x2,r2,range(12)); ring(x3,r3,[10,8,6,4,2,0]); V.append(tuple(mul(x4,a) for a in A))
    out=[]
    for x,y,z in V:
        f=min(127,round(2*K*4840*(128/127)/(4840+z/SC)))       # K = pixels for |P|=127 at z=0
        out.append(((mul(x,f)+2*cx+1)>>1,(mul(y,f)+2*cy+1)>>1))
    return out
LOG=[0]+[round(127*math.log2(i)/7) +1 if i else 0 for i in range(1,129)]
LOG=[min(127,x) for x in LOG]
def front(c,v):
    (x0,y0),(x1,y1),(x2,y2)=(c[i] for i in v)
    a,b,d,e=x1-x0,y2-y0,x2-x0,y1-y0
    p=(a*b>0)-(a*b<0); q=(d*e>0)-(d*e<0)
    l1=LOG[abs(a)]+LOG[abs(b)]; l2=LOG[abs(d)]+LOG[abs(e)]
    P=p*l1; Q=q*l2
    return P<Q
def slope(dy,dx):                             # 8.8, log tables: 1/32 octave
    if dy==0: return 0
    k=round(32*math.log2(abs(dy)))-round(32*math.log2(dx)); v=min(0x7fff,round(256*2**(k/32))); return v if dy>0 else -v
def picture(c,w,h):
    """-> pens [h][w], cost pieces"""
    ev=[0]*72; nf=0
    for v,t,e in F:
        fr=front(c,v); nf+=fr; p=t if fr else (t&1)<<2
        for k in e: ev[k]^=p|(8 if fr else 0)
    EB=np.zeros((h+1,w+2),np.uint8); dots=0; ne=0
    top=np.full(w+2,999); bot=np.full(w+2,-1)
    for (a,b),v in zip(EDGES,ev):
        if not v&7: continue
        (x0,y0),(x1,y1)=c[a],c[b]
        if x0==x1: continue
        if x1<x0: x0,y0,x1,y1=x1,y1,x0,y0
        s=slope(y1-y0,x1-x0); y=y0*256+128; ne+=1
        for x in range(x0+1,x1+1):
            y+=s; Y=min(h,max(0,y>>8)); EB[Y,x]^=v&7; dots+=1; top[x]=min(top[x],Y); bot[x]=max(bot[x],Y)
    pic=np.bitwise_xor.accumulate(EB,0)
    return pic,dict(dots=dots,edges=ne,front=nf,top=top,bot=bot)
def ang(f): K=1111-(f-7692); return (634+2*K)%1440,(462+6*K)%1440
def cost(i,oldtb=None):
    t,b=i["top"],i["bot"]; rows=0; cols=0
    for x in range(0,len(t)-1,2):
        T0=min(t[x],t[x+1]); B0=max(b[x],b[x+1])
        if B0<0: continue
        rows+=B0//4-T0//4+1.4; cols+=1
    return 3800+48*88+i["edges"]*95+i["dots"]*10.5+cols*60+rows*53
