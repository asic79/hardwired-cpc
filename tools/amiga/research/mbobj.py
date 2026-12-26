import struct
M=open("cache/ref/mb_15400_1.ram","rb").read(); o=lambda a:a&0x7ffff
W=lambda a:struct.unpack(">h",M[o(a):o(a)+2])[0]; L=lambda a:struct.unpack(">I",M[o(a):o(a)+4])[0]
SIN=[W(0xC52F9A+2*i) for i in range(5200)]
def obj(a):
    p=[]; 
    while W(a)!=-32768: p.append((W(a),W(a+2),W(a+4))); a+=6
    a+=2; e=[]
    while W(a)!=-32768: e.append((W(a)//4,W(a+2)//4)); a+=4
    return p,e
rec=[]; a=0xC793D4
for i in range(6):
    rec.append(dict(at=hex(a),dur=W(a),obj=L(a+2),ang=[W(a+6+2*k) for k in range(3)],nxt=L(a+12),nang=[W(a+16+2*k) for k in range(3)],sang=[W(a+22+2*k) for k in range(3)],step=[W(a+28+2*k) for k in range(3)])); a+=34
if __name__=="__main__":
    print(M[o(0xC793D0):o(0xC793D0)+240].hex(" ",2))
    for r in rec: print({k:(hex(v) if k in("obj","nxt") else v) for k,v in r.items()})
    for r in sorted({r["obj"] for r in rec}|{r["nxt"] for r in rec}):
        if 0xC79000<r<0xC7a000: p,e=obj(r); print(hex(r),len(p),"points",len(e),"lines",p[:12],e[:12])
    print("sin",SIN[:4],SIN[1024],max(SIN),min(SIN),SIN.index(max(SIN)))
