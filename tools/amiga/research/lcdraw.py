from lcmodel import *
from PIL import Image,ImageDraw
import sys
P=M[:,(0x72dbc-0x72800)//2:][:,:32].reshape(-1,16,2)+np.array([1,6]); SIZE=.285
def hull(Q):
    Q=sorted(map(tuple,Q))
    def h(Q):
        o=[]
        for p in Q:
            while len(o)>1 and (o[-1][0]-o[-2][0])*(p[1]-o[-2][1])-(o[-1][1]-o[-2][1])*(p[0]-o[-2][0])<=0: o.pop()
            o.append(p)
        return o[:-1]
    return h(Q)+h(Q[::-1])
def clip(poly,a,b,s):          # keep the side of a->b where s * cross >= 0
    o=[]; f=lambda p:s*((b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0]))
    for p,q in zip(poly,poly[1:]+poly[:1]):
        fp,fq=f(p),f(q)
        if fp>=0: o.append(tuple(p))
        if fp*fq<0: t=fp/(fp-fq); o.append((p[0]+t*(q[0]-p[0]),p[1]+t*(q[1]-p[1])))
    return o
def parts(i):
    """-> visible big faces [(face, 4 pixels, lit?, shadow polygon in pixels)], small's visible faces, light"""
    B,S,L,C,R=scene(i,SIZE); big=[];sm=[]
    H=lambda V:px(V@R.T)+np.array([1,6])
    for n,f in enumerate(FACES):
        q=B[list(f)]; m=q.mean(0); nm=m/np.linalg.norm(m); 
        p=P[i][list(f)]; ar=sum(p[k][0]*p[(k+1)%4][1]-p[(k+1)%4][0]*p[k][1] for k in range(4))
        if (C-m)@nm<=0: continue
        lit=(L-m)@nm>0; sh=[]
        if lit:
            hl=(L-m)@nm; hs=(S-m)@nm
            pts=[]; top=hl-.03
            for a_ in range(8):              # the cube's edges between the face's plane and the light's height
                for b_ in range(a_):
                    if np.abs(XS[a_]-XS[b_]).sum()!=2: continue
                    e=[(S[a_],hs[a_]),(S[b_],hs[b_])]
                    for lo,sg in ((0,1),(top,-1)):
                        if not e: break
                        (v0,h0),(v1,h1)=e; f0,f1=(h0-lo)*sg,(h1-lo)*sg
                        if f0<0 and f1<0: e=None; break
                        if f0<0 or f1<0: t=f0/(f0-f1); m_=(v0+t*(v1-v0),h0+t*(h1-h0)); e=[m_,(v1,h1)] if f0<0 else [(v0,h0),m_]
                    if e: pts+=[L+(v-L)*hl/(hl-h) for v,h in e]
            if len(pts)>2:
                c=(L+0*L); t=np.array(pts); uv=[k for k in range(3) if abs(nm[k])<.5]; hq=hull(t[:,uv]); fq=[tuple(v) for v in q[:,uv]]
                a2=sum(fq[k][0]*fq[(k+1)%4][1]-fq[(k+1)%4][0]*fq[k][1] for k in range(4)); 
                for k in range(4): hq=clip(hq,fq[k],fq[(k+1)%4],np.sign(a2)) if hq else hq
                if len(hq)>2: V=np.zeros((len(hq),3)); V[:,uv]=np.array(hq); V[:,3-sum(uv)]=m[3-sum(uv)]; sh=[tuple(v) for v in H(V)]
        big.append((n,p,lit,sh))
    for n,f in enumerate(FACES):
        q=S[list(f)]; m=q.mean(0); nm=m-S.mean(0)
        if (C-m)@nm>0: sm.append((n,P[i][8:][list(f)],(L-m)@nm>0))
    front=((S.mean(0)-C)@(-C))<(C@C)      # nearer than the big one's centre
    return big,sm,front,px(L@R.T)+np.array([0,7]),(R@L)[2]
if __name__=="__main__":
    A=np.load("lat2/lc.npy",mmap_mode="r"); F=[23600,23760,23900,24000,24300,24360,24500,24600,24800,24850,24900,24940]; S=Image.new("RGB",(4*330*1,3*2*215))
    for n,f in enumerate(F):
        a=np.array(A[f-23051]); im=Image.fromarray((np.stack([a>>8,a>>4&15,a&15],-1)*17).astype(np.uint8)); d=Image.new("RGB",(320,256)); g=ImageDraw.Draw(d); big,sm,front,l,z=parts(f-23054)
        def small():
            for k,p,lit in sm: g.polygon([tuple(v) for v in p],fill=((230,230,90) if lit else (90,90,230)),outline=(0,0,0))
        if not front: small()
        for k,p,lit,sh in big:
            g.polygon([tuple(v) for v in p],fill=(120,120,150) if lit else (30,30,60),outline=(0,0,0))
            if sh: g.polygon(sh,fill=(70,70,100))
        if front: small()
        g.ellipse([l[0]-5,l[1]-5,l[0]+5,l[1]+5],fill=(255,200,0)); g.text((4,40),"%d"%f,fill=(255,255,255))
        S.paste(im.crop((0,40,320,250)),(n%4*330,n//4*430)); S.paste(d.crop((0,40,320,250)),(n%4*330,n//4*430+212))
    S.save("lcd.png")
