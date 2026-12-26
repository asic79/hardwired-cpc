import pickle,zlib,numpy as np,json,lzma,sys
F=open("cache/ref/late/frames.pkl","rb"); V={}
while True:
    t,s,z=pickle.load(F)
    if t>18450: break
    V[t]=zlib.decompress(z)
g=lambda t: np.frombuffer(V[t],np.uint16).reshape(287,360)[15:271,20:340]   # hmm: the cart's lines are the recording's - 13
g=lambda t: np.frombuffer(V[t],np.uint16).reshape(287,360)[13:269,20:340]
full=g(17790); top=int(np.nonzero((full!=0).sum(1)>60)[0][0]); print("final top line",top)

z=g(18444); print("17790 against 18444:",int((full!=z).sum()))
for dy in range(-3,4):
    for dx in range(-3,4):
        n=int((np.roll(np.roll(full,dy,0),dx,1)[8:248,8:312]!=z[8:248,8:312]).sum())
        if n<4000: print("shift",dx,dy,n)
last=None
for t in range(17780,17830):
    n=int((g(t)[150:]!=z[150:]).sum())
    if n!=last: print(t,n); last=n
full=z
# a ball: the recording at the moment, log coordinates
D=json.loads(lzma.decompress(open("data/valley/balls.xz","rb").read()))
import struct
f=open("cache/ref/late/vlog.pkl","rb"); B={}
while True:
    t,z=pickle.load(f)
    if t>18442: break
    m=zlib.decompress(z); B[t-2]=[(a[4]>>16,a[5]>>16,a[8],a[3]) for a in (struct.unpack(">hiiHiiiih",m[0x4e2+30*i:0x4e2+30*i+30]) for i in range(32))]

import collections
al=[(t,x,y) for t in range(17890,18440) for P in [[(x,y) for x,y,o,_ in B[t] if not o]] for x,y in set(P) if x>24 and all(max(abs(x-a),abs(y-b))>14 or (a,b)==(x,y) for a,b in P)]
print("lone balls",len(al)); best=None
for k in (-1,0,1):
    vote=[[collections.Counter() for _ in range(40)] for _ in range(32)]; n=0
    for t,x,y in al[::max(1,len(al)//400)]:
        if y+16>256 or x+20>320 or y<16 or x<20: continue
        w=g(t+k)[y-16:y+16,x-20:x+20]; b=full[y-16:y+16,x-20:x+20]; n+=1
        for yy,xx in zip(*np.nonzero(w!=b)): vote[yy][xx][int(w[yy,xx])]+=1
    a=np.array([[max(c.values()) if c else 0 for c in r] for r in vote]); sc=a.sum(); print("frame",k,"used",n,"agreement",sc)
    if best is None or sc>best[0]: best=(sc,k,vote,n)
sc,k,vote,n=best; m=np.array([[sum(c.values())>n*.55 for c in r] for r in vote]); yy,xx=np.nonzero(m); print("frame",k,"left",xx.min()-20,"top",yy.min()-16,"size",xx.max()-xx.min()+1,yy.max()-yy.min()+1)
S=[[max(vote[y][x],key=vote[y][x].get) if m[y][x] else None for x in range(xx.min(),xx.max()+1)] for y in range(yy.min(),yy.max()+1)]
print("\n".join(" ".join(" . " if c is None else "%03x"%c for c in r) for r in S)); json.dump(dict(k=k,left=int(xx.min()-20),top=int(yy.min()-16),px=S),open("cache/ref/ball.json","w"))
