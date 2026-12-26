import sys; from capstone import *
f,a,n=sys.argv[1],int(sys.argv[2],16),int(sys.argv[3],16)
d=open(f,"rb").read(); md=Cs(CS_ARCH_M68K,CS_MODE_BIG_ENDIAN|CS_MODE_M68K_000); p=a
while p<a+n:
    k=0
    for s in md.disasm(d[p:a+n],p): print("%06x %-8s %s"%(s.address,s.mnemonic,s.op_str)); p=s.address+s.size; k=1
    if p<a+n: print("%06x dc.w %04x"%(p,int.from_bytes(d[p:p+2],"big"))); p+=2
