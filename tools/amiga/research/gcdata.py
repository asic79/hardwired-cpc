# gcfit2.json -> ../../data/ice/cubes.xz: {"y": [t, top at 50 Hz], "shapes": [t, 8 corners relative to the top]} at 25 Hz, corners nobody sees pulled in along their edges
import json,lzma,numpy as np
al={int(k):np.array(q,float) for k,(q,b) in json.load(open("ice/gcfit2.json")).items()}; K=sorted(al)
seg=[]; s=[K[0]]
for a,b in zip(K,K[1:]):
    if b-a>4: seg.append(s); s=[]
    s.append(b)
seg.append(s); print("parts",[(s[0],s[-1],len(s)) for s in seg])
def pull(q):
    q=q.copy()
    for i in range(4):
        t,b=q[i].copy(),q[i+4].copy(); nb=[(i+1)&3,(i-1)&3]
        f=lambda y:t[0]+(b[0]-t[0])*(y-t[1])/(b[1]-t[1])
        a=-6 if all(al_q[n][1]<2 for n in nb) else -14; c=261 if all(al_q[n+4][1]>253 for n in nb) else 269
        if t[1]<a: q[i]=(f(a),a)
        if b[1]>c: q[i+4]=(f(c),c)
        q[i][0]=min(max(q[i][0],q[i+4][0]-24),q[i+4][0]+24)
    return q
out=dict(parts=[]); H=[]
for s in seg:
    P=[]
    for t in range(s[0],s[-1]+1):
        k=t if t in al else min(s,key=lambda v:abs(v-t)); al_q=al[k]; P.append(pull(al_q))
    P=np.array(P); top=P[:,:,1].min(1); h=P[:,:,1].max(1)-top; H.append((h.max(),s[0]+int(h.argmax()))); W=(P[:,:,0].min(),P[:,:,0].max()); print("height max",H[-1],"x",W,"y",P[:,:,1].min(),P[:,:,1].max(),"top step",abs(np.diff(top)).max(),[s[0]+int(i) for i in np.argsort(-abs(np.diff(top)))[:6]])
    out["parts"].append(dict(first=s[0]-4303,corners=[[[int(round(x)),int(round(y))] for x,y in p] for p in P]))
raw=json.dumps(out,separators=(",",":")).encode(); open("../../data/ice/cubes.xz","wb").write(lzma.compress(raw,preset=9)); print("bytes",len(lzma.compress(raw,preset=9)))
