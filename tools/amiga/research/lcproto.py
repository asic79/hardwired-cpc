# the light cubes as bands for cubedraw.inc: pens 1-3 big faces by axis, 4-6 the same in shadow, 7-9 small cube's faces by axis, 0 black
from lcdraw import *
import lcdraw, lcmodel as Q, collections, sys, zlib, time
base=Q.scene
def sc(i,s=None):
    B,S,L,C,R=base(i,.285); return B,S,R.T@(1.4*Q.raw(i+1,0x72f5e)/Q.K),C,R
lcdraw.scene=sc
AX=[0,0,1,1,2,2]                                     # faces 0/1, 2/3, 4/5 are opposite
def grid(p): return tuple((int(round(x))>>1,int(round(y))>>1) for x,y in p)
def edge(a,b):                                        # -> first pair, x's  (as c_edges)
    (x0,y0),(x1,y1)=a,b
    if y0>y1: x0,y0,x1,y1=x1,y1,x0,y0
    if y0==y1: return y0,[]
    d=abs(x1-x0)*256//(y1-y0); d=-d if x1<x0 else d; return y0,[x0*256+128+d*i>>8 for i in range(y1-y0)]
def shape(i):
    big,sm,front,l,z=parts(i); polys=[]
    S=[(7+AX[k],grid(p),None) for k,p,_ in sm]
    if not front: polys+=S
    for k,p,lit,sh in big:
        f=grid(p); polys.append((1+AX[k],f,None))
        if len(sh)>2:
            g=grid(sh); g=tuple(a for a,b in zip(g,g[1:]+g[:1]) if a!=b)
            if len(g)>2: polys.append((4+AX[k],g,f))
    if front: polys+=S
    top=min(y for _,p,_ in polys for _,y in p); mv=lambda p:tuple((x,y-top) for x,y in p) if p else None
    return top,[(c,mv(p),mv(f)) for c,p,f in polys]
def rows(polys):
    n=max(y for _,p,_ in polys for _,y in p); E={}; per=[]
    def span(p):                                      # row -> ((x, edge) left, right)
        o={}
        for a,b in zip(p,p[1:]+p[:1]):
            e=(min(a,b),max(a,b)); y0,xs=E.setdefault(e,edge(*e))
            for j,x in enumerate(xs):
                r=o.get(y0+j); v=(x,e); o[y0+j]=(v,v) if r is None else (min(r[0],v),max(r[1],v))
        return o
    sp=[]
    for c,p,f in polys:
        s=span(p)
        if f:
            g=span(f); t={}
            for y,(a,b) in s.items():
                if y in g:
                    ga,gb=g[y]; a=ga if a[0]<=ga[0]+1 else a; b=gb if b[0]>=gb[0]-1 else b    # its border is the face's
                    if a[0]<b[0]: t[y]=(a,b)
            s=t
        sp.append((c,s))
    out=[]
    for y in range(n):
        iv=[(s[y],c) for c,s in sp if y in s]; pts=sorted({v for (a,b),_ in iv for v in (a,b)}); l=[]
        for v in pts:
            c=0
            for (a,b),k in iv:
                if a[0]<=v[0]<b[0]: c=k
            if l and l[-1][0][0]==v[0]: l[-1]=(l[-1][0],c); 
            else: l.append((v,c))
        q=[]; pc=0
        for v,c in l:
            if c!=pc: q.append((v[1],c)); pc=c
        out.append(tuple(q))
    return out,E
def painted(l,E,y):
    r=[0]*160; at=[E[e][1][y-E[e][0]] for e,_ in l]+[160]
    for k,(_,c) in enumerate(l): r[at[k]:at[k+1]]=[c]*(at[k+1]-at[k])
    return r
def bands(out,E):                                     # keep the order above if it draws the same
    o=[]
    for y,l in enumerate(out):
        if o:
            p=o[-1]
            if all(0<=y-E[e][0]<len(E[e][1]) for e,_ in p):
                at=[E[e][1][y-E[e][0]] for e,_ in p]
                if at==sorted(at) and painted(p,E,y)==painted(l,E,y): l=p
        o.append(l)
    return o
def tables(o):                                        # edges -> tables: one whose pairs do not overlap
    use={}
    for y,l in enumerate(o):
        for e,_ in l: a=use.setdefault(e,[y,y]); a[1]=y
    return use
if __name__=="__main__":
    t0=time.time(); N=collections.Counter(); Z=b""; ords=collections.Counter(); tot=[]; mx=[]
    for i in range(420,1890,4):
        top,p=shape(i); r,E=rows(p); o=bands(r,E); use={e for l in o for e,_ in l}
        full={e:(E[e][0],E[e][0]+len(E[e][1])) for e in use}; T=[]          # the Z80 steps whole edges
        name={}
        for e,(a,b) in sorted(full.items(),key=lambda t:t[1]):
            k=next((k for k,x in enumerate(T) if x<=a),None)
            if k is None: k=len(T); T.append(0)
            T[k]=b; name[e]=k
        B=[]; 
        for l in o:
            k=tuple((name[e],c) for e,c in l)
            if not B or B[-1][1]!=k: B.append([0,k])
            B[-1][0]+=1
        for _,k in B: ords[k]+=1
        mx.append((len(T),len(use),len(B),max(len(k) for _,k in B),len(o))); pts={v for e in use for v in e}
        P=sorted(pts); ix={v:n for n,v in enumerate(P)}; num=globals().setdefault("num",{})
        Z+=bytes(v&255 for q in P for v in q)+bytes(v for e in use for v in (ix[e[0]],ix[e[1]],name[e]))+b"".join(bytes((n,num.setdefault(k,len(num))&255,num[k]>>8)) for n,k in B)
        tot.append(2*len(pts)+3*len(use)+3*len(B))
    m=np.array(mx); print("tables, edges, bands, edges a row, pairs: max",m.max(0),"mean",m.mean(0).round(1)); print(len(mx),"shapes; bytes each",np.mean(tot).round(0),max(tot),"packed ~",len(zlib.compress(Z,9))/len(mx)); print("orders",len(ords),"used once",sum(v==1 for v in ords.values()),"bytes",sum(3*len(k) for k in ords)); print(round(time.time()-t0),"s")
