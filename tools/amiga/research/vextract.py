# -> data/valley/valley.xz: the picture's pens, the ball, the balls' starts and events without the original's stalls
s=open("cache/ref/vf2.py").read(); a=s.index("z=g(18444)"); exec(s[:a])
q0=np.frombuffer(V[18444],np.uint16).reshape(287,360)[17:273,20:340]
MAP={0x000:(0,0),0x225:(0,1),0x336:(0,1),0x338:(0,1),0x346:(0,1),0x356:(1,1),0x447:(1,1),0x44a:(1,1),0x558:(1,1),0x55b:(1,1),0x669:(0,2),0x779:(0,2),0x77a:(1,2),0x88a:(1,2),0xaac:(2,2),0xddf:(3,3)}
MAP.update({c:(0,0) for c in np.unique(q0).tolist() if c not in MAP}); print("lines above 144 empty:",not (q0[:144]>0x112).any())
pen=["".join(str(MAP[int(q0[y,x])][(x+y)&1]) for x in range(320)) for y in range(144,256)]
D=json.loads(lzma.decompress(open("data/valley/balls.xz","rb").read())); ev=D["events"]; A=D["at"]
import collections
st=collections.Counter(t for t,_,v in ev if v=="still"); gone={}; alive=32; full_=0; part=[]
E=collections.defaultdict(list)
for t,i,v in ev:
    if v!="still": E[t].append((i,v))
steps=[]; n=32; stall=[]
for t in range(A+1,18441):
    if st[t]:
        (stall if st[t]>=n-len([1 for i,v in E[t] if v is None]) else part).append(t)
    if t not in stall: steps.append((t,E[t]))
    elif E[t]: print("events in a stall",t,E[t][:2])
    n-=sum(v is None for _,v in E[t])
print("steps",len(steps),"stalls",len(stall),stall[:40],"partly still",part[:10])
ball=json.load(open("cache/ref/ball.json"))["px"][:11]; ball=[r[:11] for r in ball]
fade=[(t,sorted({int(c) for c in np.unique(g(t)[:130])}-{0})) for t in range(17800,17842,2)]; print([(t,[f"{c:03x}" for c in f]) for t,f in fade])
out=dict(pen=pen,ball=ball,start=D["start"],steps=[[ [i,v] for i,v in e] for _,e in steps],first=steps[0][0],last=steps[-1][0])
open("data/valley/valley.xz","wb").write(lzma.compress(json.dumps(out,separators=(",",":")).encode(),preset=9))
