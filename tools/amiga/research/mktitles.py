import numpy as np,lzma,struct
im=np.load("cache/ref/glz.npz")["im"]; F=7540; o=b"HWT1"
for f in (7555,7590,7618,7650):
    q=im[f-F]; m=(q!=0x104); m[:17]=0; m[230:]=0; y=np.nonzero(m[:,28:348].any(1))[0]; a,b=y[0],y[-1]+1
    o+=struct.pack("<BB",a-13,b-a)+np.packbits(m[a:b,28:348],axis=1).tobytes()
open("data/glenz/titles.xz","wb").write(lzma.compress(o,preset=9)); print(len(o))
