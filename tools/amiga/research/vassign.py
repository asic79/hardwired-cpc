"""16 sprites of 16x16 for the balls: groups that fit together, kept from frame to frame; what has to be redrawn, what is lost"""
import json,lzma,sys,collections
D=json.loads(lzma.decompress(open("data/valley/valley.xz","rb").read())); ball=D["ball"]; px=[(x,y) for y,r in enumerate(ball) for x,c in enumerate(r) if c]
s=[list(p) for p in D["start"]]; on=[1]*32; P=[]
for st in D["steps"]:
    ev={i:v for i,v in st}
    for i in range(32):
        if not on[i]: continue
        if i in ev:
            v=ev[i]
            if v is None: on[i]=0
            else: s[i]=[v[0],v[1],v[2],v[3]]
        else: p=s[i]; p[0]+=p[2]; p[1]+=p[3]; p[3]+=0x1800
    P.append({i:(s[i][0]>>16,s[i][1]>>16) for i in range(32) if on[i]})
print("frames",len(P),"x",min(x for p in P for x,_ in p.values()),max(x for p in P for x,_ in p.values()),"y",min(y for p in P for _,y in p.values()),max(y for p in P for _,y in p.values()))
def go(tol,N=16,W=16,H=16,quiet=False):
    mx,my=W-11,H-11; prev=[]; R=[]; lost=[]; err=0; cnt=[]
    for p in P:
        # distinct places
        rep={}; 
        for i,q in p.items(): rep.setdefault(q,i)
        left=dict(p); groups=[]
        for g in prev:                                   # g: (members, content {i:(dx,dy)})
            m=[i for i in g[0] if i in left]
            while m:
                xs=[p[i][0] for i in m]; ys=[p[i][1] for i in m]
                if max(xs)-min(xs)<=mx and max(ys)-min(ys)<=my: break
                m=m[:-1]
            if m:
                groups.append([m,g[1]]); [left.pop(i) for i in m]
        for i in sorted(left,key=lambda i:p[i]):
            for g in groups:
                xs=[p[j][0] for j in g[0]]+[p[i][0]]; ys=[p[j][1] for j in g[0]]+[p[i][1]]
                if max(xs)-min(xs)<=mx and max(ys)-min(ys)<=my: g[0]=g[0]+[i]; break
            else: groups.append([[i],None])
        # merge groups while too many
        def fits(a,b):
            xs=[p[j][0] for j in a+b]; ys=[p[j][1] for j in a+b]; return max(xs)-min(xs)<=mx and max(ys)-min(ys)<=my
        while len(groups)>N:
            pr=[(len(a[0])+len(b[0]),i,j) for i,a in enumerate(groups) for j,b in enumerate(groups) if i<j and fits(a[0],b[0])]
            if not pr: break
            _,i,j=min(pr); groups[i]=[groups[i][0]+groups[j][0],None]; groups.pop(j)
        n=0; new=[]
        for m,c in groups:
            x0=min(p[i][0] for i in m); y0=min(p[i][1] for i in m); want={(p[i][0]-x0,p[i][1]-y0) for i in m}
            if c is not None:
                best=None
                for ox in (-1,0,1):
                    for oy in (-1,0,1):
                        w={(a+ox,b+oy) for a,b in want}
                        e=max(max(min(max(abs(a-u),abs(b-v)) for u,v in c) for a,b in w),max(min(max(abs(a-u),abs(b-v)) for u,v in w) for a,b in c))
                        if best is None or (e,abs(ox)+abs(oy))<best: best=(e,abs(ox)+abs(oy))
                e=best[0]
            if c is None or e>tol: n+=1; c=want
            elif e: err+=1
            new.append([m,c])
        cnt.append(len(new)); R.append(n); prev=new
        if len(new)>N:                                   # how much of the picture the least needed one would take away
            pic=[{(p[i][0]+x,p[i][1]+y) for i in m for x,y in px} for m,_ in new]; al=[len(a-set().union(*(b for b in pic if b is not a))) for a in pic]; lost.append(min(al))
    c=collections.Counter(R); print(f"tolerance {tol}: groups at most {max(cnt)}, frames above {N}: {sum(x>N for x in cnt)}; redrawn a frame {sorted(c.items())}, sum {sum(R)}; a pixel off {err}; pixels lost {sorted(lost)[-5:]}"); return R,cnt
if __name__=="__main__":
    for tol in (0,1): r,c=go(tol)
    print("frames with most redraws",[ (i,n) for i,n in enumerate(r) if n>3][:30]); print("counts",c[::25])
