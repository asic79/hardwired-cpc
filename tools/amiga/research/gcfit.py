# the jelly cubes' 8 corners per frame: a rendered model fitted to the recording, frame from frame.  gcfit.py FIRST LAST STEP OUT
import numpy as np,sys,json,collections,time,ctypes
L=ctypes.CDLL('./libgcfit.so')
a=np.load("ice/gc.npy",mmap_mode="r"); box={int(b[0]):b for b in np.load("ice/gcbox.npy")}
UP={0x152:0,0x263:1,0x374:2,0x485:3,0x596:4}; LO={0x254:0,0x365:1,0x476:2,0x587:3,0x698:4}
def lab(k):
    v=a[k-21881]; o=np.full(v.shape,-1,np.int8)
    for q in (UP,LO):
        for c,s in q.items(): o[v==c]=s
    o[(o<0)&(v!=0)&(v!=0x105)]=9; return o
# corners: TL TB TR TF BL BB BR BF; faces (corners, shade, front)
FR=[((0,3,7,4),2),((3,2,6,7),1)]; BK=[((0,1,5,4),2),((1,2,6,5),1)]; TOP=(0,1,2,3); BOT=(4,5,6,7)
Y,X=np.mgrid[0:256,60:262]
def inside(p):
    c=None; ar=sum(p[i][0]*p[(i+1)%4][1]-p[(i+1)%4][0]*p[i][1] for i in range(4))
    if ar==0: return np.zeros(X.shape,bool)
    for i in range(4):
        (x0,y0),(x1,y1)=p[i],p[(i+1)%4]; e=((x1-x0)*(Y-y0)-(y1-y0)*(X-x0))*(1 if ar>0 else -1)>=0; c=e if c is None else c&e
    return c
def render(q):
    f=np.zeros(X.shape,np.int16); n=np.zeros(X.shape,np.int16)
    for ix,s in FR+BK:
        m=inside([q[i] for i in ix]); f+=m*s; n+=m
    m=inside([q[i] for i in TOP]); n+=m; m=inside([q[i] for i in BOT]); n+=m
    return np.where(n>0,f,-1)
def loss(q,l): return int((render(q)!=l).sum())
def fit(q,l):
    r=(ctypes.c_int*16)(*[int(v) for p in q for v in p]); l=np.ascontiguousarray(l,np.int8); b=L.fit(r,l.ctypes.data_as(ctypes.c_char_p)); return [(r[2*i],r[2*i+1]) for i in range(8)],b
if __name__=="__main__":
    A,B,S=map(int,sys.argv[1:4]); out={}; t0=time.time()
    print(collections.Counter({hex(c):0 for k in range(A,B,40) for c in np.unique(a[k-21881])}).keys())
    q=None
    for k in range(A,B,S):
        if k not in box: continue
        _,x0,x1,y0,y1,_=box[k]; l=lab(k)[:,60:262]
        if q is None: w=x1-x0; q=[(x0,y0+5),(x0+w*.52//1,y0),(x1,y0+5),(x0+w*.4//1,y0+12),(x0+3,y1-60*w//160),(x0+w*.52//1,y1-85*w//160),(x1-3,y1-50*w//160),(x0+w*.4//1,y1)]
        q,b=fit(q,l); out[k]=(q,b)
        if len(out)<4 or len(out)%40==0: print(k,b,[(int(x),int(y)) for x,y in q],round(time.time()-t0),flush=True)
        if time.time()-t0>float(sys.argv[5]) : break
    json.dump({k:([(int(x),int(y)) for x,y in q],b) for k,(q,b) in out.items()},open(sys.argv[4],"w"))
