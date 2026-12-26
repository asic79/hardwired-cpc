import sys,json,lzma; sys.path.insert(0,"tools"); import zxpack
D=json.loads(lzma.decompress(open("data/valley/valley.xz","rb").read())); p=D["pen"][4:]; print(len(p),"lines; first",p[0].count("0"))
while len(p)<112: p.append("0"*320)
by=lambda y: bytes(sum((int(p[y][x+k])&1)<<7-k|(int(p[y][x+k])>>1)<<3-k for k in range(4)) for x in range(0,320,4))
rows=[b"".join(by(8*r+l) for l in range(8)) for r in range(14)]; rc=[b"".join(bytes(by(8*r+l)[x] for l in range(8)) for x in range(80)) for r in range(14)]; ri=[b"".join(by(8*r+l) for l in (0,2,4,6,1,3,5,7)) for r in range(14)]
for n,q in (("lines",rows),("columns",rc),("even, odd",ri)): z=[len(zxpack.encode(r)) for r in q]; print(n,sum(z),z)
