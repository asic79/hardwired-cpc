# -> data/ice/ice.xz: the plane's outline per frame, the caption, the letters' times (recording frames - 4303)
import numpy as np,json,lzma,os,hashlib
from PIL import Image,ImageDraw
Q=np.load("cache/ref/ice/quad.npy"); A=np.load("cache/ref/ice/a.npy")
def hull(p):
    p=sorted(set(p)); 
    def half(p):
        h=[]
        for q in p:
            while len(h)>1 and (h[-1][0]-h[-2][0])*(q[1]-h[-2][1])-(h[-1][1]-h[-2][1])*(q[0]-h[-2][0])<=0: h.pop()
            h.append(q)
        return h
    a,b=half(p),half(p[::-1]); return a[:-1]+b[:-1]
def fill(h):
    """our filler: per line left, right from the outline"""
    L={};n=len(h)
    if n==1: return {h[0][1]:(h[0][0],h[0][0])}
    for i in range(n):
        (x0,y0),(x1,y1)=h[i],h[(i+1)%n]
        if y0>y1: x0,y0,x1,y1=x1,y1,x0,y0
        for y in range(y0,y1+1):
            xs=[x0,x1] if y0==y1 else [x0+round((x1-x0)*(y-y0)/(y1-y0))]
            for x in xs: a,b=L.get(y,(999,-1)); L[y]=(min(a,x),max(b,x))
    return L
def simplify(h,m):
    """drop corners while the picture hardly changes"""
    def err(h): f=fill(h); q=np.zeros((256,320),bool); [q.__setitem__((y,slice(a,b+1)),True) for y,(a,b) in f.items()]; return int((q!=m).sum())
    e0=err(h); 
    while len(h)>3:
        c=[(err(h[:i]+h[i+1:]),i) for i in range(len(h))]; e,i=min(c)
        if e>max(e0+2,int(m.sum())//25,6) and len(h)<=6: break
        h=h[:i]+h[i+1:]
    return h,err(h)
quad=[]; errs=[]
for t in range(20280,20409):
    m=Q[t-20255]==0x105; pts=[(int(x),int(y)) for y,x in np.argwhere(m)]
    if not pts: quad.append([]); continue
    h,e=simplify(hull(pts),m); quad.append(h); errs.append((e,int(m.sum()),t,len(h)))
print("plane: corners at most",max(len(h) for h in quad),"worst",sorted(errs,key=lambda q:-q[0]/max(20,q[1]))[:5],"sum",sum(e[0] for e in errs))
c=A[20700-20421][23:101].astype(int); lum=((c>>4&15)*2+(c&15)); print("caption shades",[(hex(v),int(n)) for v,n in zip(*np.unique(c,return_counts=True))])
cap=[[int(v) for v in r] for r in c]
ids={}; runs=[]; low=A[:,122:240]
for i,x in enumerate(low):
    s=ids.setdefault(hashlib.md5(x.tobytes()).digest(),len(ids))
    if not runs or runs[-1][1]!=s: runs.append((20421+i,s))
print("field turns blue: whole line 200 blue from",next(t for t in range(20380,20420) if (Q[t-20255][200]==0x105).all()),"line 121 from",next(t for t in range(20380,20420) if (Q[t-20255][121]!=0).any()))
letters=[t for t in range(20400,20421) if (Q[t-20255][126:]!=0x105).any() and t>20408]; print("letters' pixels first at",letters[:3])
for t in (20408,20410,20412,20414,20416,20418,20420): 
    v=Q[t-20255][126:]; u,n=np.unique(v,return_counts=True); print(t,[(hex(a),int(b)) for a,b in zip(u,n)][:8], "caption",[hex(x) for x in np.unique(Q[t-20255][16:64])])
os.makedirs("data/ice",exist_ok=True); open("data/ice/ice.xz","wb").write(lzma.compress(json.dumps(dict(quad=[[t-4303+20280,h] for t,h in enumerate(quad)],caption=cap,times=[t-4303 for t,_ in runs])).encode())); print("bytes",os.path.getsize("data/ice/ice.xz"),"showings",len(runs))
S=Image.new("RGB",(2*660,3*110)); inks=[0,0x124,0x346,0x568]
def near(v,I): return min(I,key=lambda c:sum(((c>>s&15)-(v>>s&15))**2 for s in (8,4,0)))
for k,I in enumerate((None,[0,0x124,0x346,0x568],[0,0x124,0x235,0x457],[0,0x013,0x235,0x457],[0,0x235,0x457,0x568])):
    im=np.array([[v if I is None else near(v,I) for v in r] for r in cap]); S.paste(Image.fromarray((np.dstack([im>>8,im>>4&15,im&15])*17).astype(np.uint8)).resize((640,96),0),(k%2*660,k//2*110))
S.save("cache/ref/icecap.png")
