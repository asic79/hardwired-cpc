import pickle,zlib,struct,json,lzma,sys
sys.path.insert(0,"tools"); import zxpack
L={}; f=open("cache/ref/late/vlog.pkl","rb")
while True:
    t,z=pickle.load(f)
    if t>18442: break
    m=zlib.decompress(z); L[t-2]=[struct.unpack(">hiiHiiiih",m[0x4e2+30*i:0x4e2+30*i+30]) for i in range(32)]     # by the recording's frames
A,B=17792,18440
start=[(L[A][i][4],L[A][i][5],L[A][i][2],L[A][i][1]) for i in range(32)]; ev=[]        # x, y, vx, vy
for t in range(A+1,B+1):
    for i in range(32):
        a,b=L[t-1][i],L[t][i]
        if a[8]: continue
        if b[8]: ev.append((t,i,None)); continue
        if a==b: ev.append((t,i,"still")); continue
        free=(b[5]-a[5]==a[1] and b[4]-a[4]==a[2] and b[1]==a[1]+0x1800 and b[2]==a[2])
        if not free: ev.append((t,i,(b[4],b[5],b[2],b[1])))
still=sum(e[2]=="still" for e in ev); b=[e for e in ev if isinstance(e[2],tuple)]; print("events",len(ev),"still",still,"gone",sum(e[2] is None for e in ev),"bounces",len(b),"in different ones",len({(t,v) for t,_,v in b}))
first={i:next((t for t in range(A+1,B+1) if L[t][i]!=L[t-1][i]),None) for i in range(32)}; print("start moving",sorted(set(first.values())))
# the CPC's numbers: x, y 8.8 (128 lines of picture: x of 320 as 9.7), speeds 8.8; a bounce puts a ball where the original's is
def sim(shift):
    q=lambda v:(v+(1<<shift-1))>>shift; s=[[q(v) for v in p] for p in start]; g=0x1800/2**shift; bad=0; far=0; n=0; E={}
    for t,i,v in ev: E.setdefault(t,{})[i]=v
    on=[1]*32; acc=0
    for t in range(A+1,B+1):
        for i in range(32):
            if not on[i]: continue
            e=E.get(t,{}).get(i,0)
            if e is None: on[i]=0; continue
            if e=="still": continue
            if e: s[i]=[q(v) for v in e]
            else: p=s[i]; p[0]+=p[2]; p[1]+=p[3]; p[3]+=int(g)
            k=1<<16-shift; o=L[t][i]; d=max(abs(s[i][0]//k-(o[4]>>16)),abs(s[i][1]//k-(o[5]>>16))); far=max(far,d); bad+=d>0; n+=1
    return n,bad,far
for sh in (8,7,6): print(f"fractions of {16-sh} bits, gravity {0x1800/2**sh}: ball places, off by a pixel, at most",sim(sh))
raw=bytearray(); last=A
for t,i,v in ev:
    if v=="still": continue
    raw+=bytes([t-last,i|(0x80 if v is None else 0)]); last=t
    if v: raw+=b"".join(struct.pack("<h",max(-32768,min(32767,(c+(64 if k<2 else 64))>>7))) for k,c in enumerate(v))
print("bounces on the cart",len(raw),"packed",len(zxpack.encode(bytes(raw))))
open("data/valley/balls.xz","wb").write(lzma.compress(json.dumps(dict(at=A,start=start,events=ev),separators=(",",":")).encode(),preset=9))
