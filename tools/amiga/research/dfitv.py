# recording frames against the formula: which angle, which blend, where the centre is, for frames all over the part
import pickle,zlib,struct,json,math,numpy as np
d=json.load(open("cache/ref/dots.json")); A=np.array(d["points"],float); B=np.array(d["cube"],float); pos={int(r[0]):(int(r[1]),int(r[2])) for r in np.load("cache/ref/dpos.npy")}
want=[18480,18500,18530,18600,18945,18960,19000,19050,19101,19150,19200,19250,19300,19351,19400,19450,19500,19515,19518,19519,19520,19521,19522,19523,19524,19526,19530,19540,19550,19560,19564,19565,19566,19567,19570,19600,19650,19690,19695]
F=open("cache/ref/late/frames.pkl","rb"); V={}
while True:
    try: t,s,z=pickle.load(F)
    except EOFError: break
    if t>max(want): break
    if t in want: V[t]=np.frombuffer(zlib.decompress(z),np.uint16).reshape(s)[13:269,20:340]
def pts(P,j):
    a=math.radians(4*(j+1)); S,C=math.sin(a),math.cos(a); x,y,z=P.T; y1=y*C-z*S; z1=y*S+z*C; X=x*S+z1*C; Z=z1*S-x*C
    return np.trunc(y1*256/(Z-3000)).astype(int),np.trunc(X*256/(Z-3000)).astype(int)
for t in want:
    if t not in V: print(t,"-"); continue
    h=V[t]==0x89b; n=int(h.sum()); px,py=pos.get(t,(89,10)); best=[]
    pad=np.zeros((400,500),bool); pad[60:316,60:380]=h
    ks=(0,) if t<19516 else (45,) if t>19568 else range(0,46,1)
    for k in ks:
        P=A+(B-A)*k/45
        for j in range(90):
            x,y=pts(P,j)
            for dx in range(-4,5):
                for dy in range(-4,5):
                    c=int(pad[np.clip(y+py+82+dy+60,0,399),np.clip(x+px+71+dx+60,0,499)].sum()); best.append((c,j,k,dx,dy))
    best.sort(reverse=True); b=best[0]; print(t,"lit",n,"best",b,"second",best[1][:5],"j-(t-18535)%90 =",(b[1]-(t-18535))%90,"pos",(px,py),flush=True)
