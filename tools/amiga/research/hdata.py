# data/valley/hand.xz: the hand's picture (128 lines, + the arm's), its way, when each cell of the valley goes
import json,lzma,numpy as np
A=np.load("cache/ref/hand_v.npy"); T0=19744; val=A[0]>0; last=np.load("cache/ref/hand_last.npy"); dark=np.load("cache/ref/hand_dark.npy"); o=json.load(open("cache/ref/hand_way.json")); P=np.load("cache/ref/hand_all.npy")
way=[[int(v) for v in o[str(t)][2:]] for t in range(19746,20258)]; assert all(o[str(t)][0]>.9 for t in range(19746,20258))
R=54; px=np.argwhere(val); t=np.zeros((R,80),int); F=np.arange(19919,20244,2); tot=0
def cost(l,d): return (np.maximum(0,l[:,None]+1-F[None])+np.maximum(0,F[None]-d[:,None])).sum(0)
for r in range(R):
    for c in range(80):
        m=(slice(148+2*r,150+2*r),slice(4*c,4*c+4)); v=val[m]
        if v.any(): l,d=last[m][v],dark[m][v]; k=cost(l,d); tol=0
        else: q=px[(np.abs(px[:,0]-149-2*r)+np.abs(px[:,1]-4*c-1.5)).argmin()]; k=cost(last[q[0],q[1]][None],dark[q[0],q[1]][None])
        good=F[k<=k.min()+2]; tot+=int(k.min()); n=[t[i_,j_] for i_,j_ in ((r,c-1),(r-1,c),(r-1,c-1)) if i_>=0 and j_>=0 and t[i_,j_] in good]; t[r,c]=n[0] if n else good[len(good)//2]
print("error left, pixels x frames",tot)
arm=[int(v) for v in P[112]]; ring=[[int(v) for v in P[r]] for r in range(128,136)]
json.dump(None,open("/dev/null","w")); d=dict(hand=P[:128].tolist(),arm=arm,ring=ring,way=way,gone=(t-4303).tolist()); open("data/valley/hand.xz","wb").write(lzma.compress(json.dumps(d,separators=(",",":")).encode(),preset=9)); print("way",way[0],way[-1],"gone",t.min()-4303,t.max()-4303, "largest step",max(abs(a-b) for p,q in zip(way,way[1:]) for a,b in zip(p,q)))
