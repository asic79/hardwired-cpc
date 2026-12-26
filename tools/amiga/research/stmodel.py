import struct,numpy as np
R=lambda f:open(f"cache/ref/st_{f}_1.ram","rb").read()
m=R(16761); W=lambda m,a:struct.unpack(">h",m[a:a+2])[0]
SIN=lambda b:W(m,0x6183a+(int(b)&~1)); COS=lambda b:W(m,0x61dda+(int(b)&~1))
s16=lambda v:(v+32768&65535)-32768
hi2=lambda v:s16((v>>16)*2)
def pts(m): return [tuple(W(m,0x6c444+6*i+2*k) for k in range(3)) for i in range(50)]
def project(p,a,dist):
    (s0,c0),(s1,c1),(s2,c2)=((SIN(q),COS(q)) for q in a); o=[]        # order: ang0 (94c), ang1 (950), ang2 (954)
    for x,y,z in p:
        d0=hi2(x*c0-y*s0); d4=hi2(y*c0+x*s0)                       # z
        n4=hi2(d4*c2-z*s2); n5=hi2(z*c2+d4*s2)
        x2=hi2(d0*s1+n5*c1); z2=hi2(n5*s1-d0*c1)
        d=s16(z2-dist)
        if d==0: o.append(None); continue
        o.append((int(x2*128/d)+0xa8,int(n4*128/d)+0x6c))
    return o
if __name__=="__main__":
    v=np.load("cache/ref/st.npy",mmap_mode="r")
    L=lambda m,a:struct.unpack(">i",m[a:a+4])[0]>>16
    for f in (16761,16900,17000,17100):
        M=R(f); a=[L(M,0x6c94c+4*i) for i in range(3)]; dist=W(M,0x6c156); q=project(pts(M),a,dist)
        # what the program itself has in chip memory at 0
        own=[(W(M,4*i),W(M,4*i+2)) for i in range(50)]
        fit=[]
        for df in range(-3,5):
            g=v[f+df-16600]; lit=lambda x,y:0<=x<320 and 0<=y<256
            for ox in range(16,25):
                for oy in range(8,18):
                    k=[(x,y) for x,y in own if lit(x,y) and 0<=y+oy<287 and x+ox<360]; fit.append((sum(g[y+oy,x+ox]!=0 for x,y in k)/max(1,len(k)),df,ox,oy))
        print(f,a,dist,"model = memory:",sum(p==r for p,r in zip(q,own)),"of 50",[(p,r) for p,r in zip(q,own) if p!=r][:4],"recording",max(fit))
