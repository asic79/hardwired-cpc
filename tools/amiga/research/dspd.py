import zlib,struct,numpy as np,json,itertools
r=zlib.decompress(open("cache/ref/late/18600_1.ram.z","rb").read()); w=lambda a: struct.unpack_from(">h",r,a-0xC00000)[0]
def shape(a):
    o=[]
    while w(a)!=0x456e: o.append((w(a),w(a+2),w(a+4))); a+=6
    return np.array(o,float)
A,B=shape(0xC76360),shape(0xC76794); print("points",len(A),len(B),"cube?",B[:4].tolist()); L=json.load(open("cache/ref/dlists.json"))
sn=lambda a: w(0xC6183A+a%1440)/32768; cs=lambda a: w(0xC61DDA+a%1440)/32768
def pic(P,a0,a1,a2,dist=3000):
    x,y,z=P.T; u=x*cs(a0)-y*sn(a0); v=x*sn(a0)+y*cs(a0); y1=v*cs(a1)-z*sn(a1); z1=v*sn(a1)+z*cs(a1); X=u*sn(a2)+z1*cs(a2); Z=z1*sn(a2)-u*cs(a2)
    return np.trunc(X*256/(Z-dist)).astype(int)+86,np.trunc(y1*256/(Z-dist)).astype(int)+86,Z
S=[k*16 for k in range(-4,5)]; best=[]
Q={j:set(map(tuple,L[j])) for j in (0,1,20,50)}
for sp in itertools.product(S,repeat=3):
    n=0
    for off in (0,1):
        X,Y,_=pic(A,*[(20+off)*s%1440 for s in sp]); best.append((len(Q[20]&(set(zip(Y.tolist(),X.tolist())))),off,sp))
best.sort(reverse=True); print(best[:4])
_,off,sp=best[0]
print("all pictures:",min(len(set(map(tuple,L[j]))&set(zip(*[q.tolist() for q in pic(A,*[(j+off)*s%1440 for s in sp])[1::-1]]))) - len(set(map(tuple,L[j]))) for j in range(90)))
json.dump(dict(points=A.astype(int).tolist(),cube=B.astype(int).tolist(),speeds=sp,off=off),open("cache/ref/dots.json","w"))
