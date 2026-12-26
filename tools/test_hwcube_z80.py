#!/usr/bin/env python3
"""[hwcubez]: src/hw/cube.asm as assembled (build/cube_o.bin), run in the z80 module with the banks and ROMs it sees,
against tools/hwcube.py's model: the tables and every hole it works out before the part, that nothing is written over
its ROM, the pictures byte for byte, the dots frame by frame (30 frames may differ: dots that cross on a pixel).
    test_hwcube_z80.py [PICTURES [the dots until this frame]]     all 799 and 10700: half a minute each"""
import sys,re,pathlib,z80; ROOT=pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT/"tools")); import hwcube as M
B=ROOT/"build"; rd=lambda f:{m[1]:int(m[2],16)&65535 for m in re.finditer(r"^([\w.]+): EQU 0x(\w+)",open(B/f).read(),re.M)}
s=rd("cube_o.sym"); k=rd("kern.inc")|rd("bobs_s.inc"); m=z80.Z80Machine(); mem=m.memory; put=lambda a,b:m.set_memory_block(a,bytes(b)); get=lambda a,n:bytes(mem[a:a+n])
page=(B/"cube_o.bin").read_bytes().ljust(16384,b"\0"); banks={0:bytes(16384),0xC6:bytes(16384),0xC7:bytes(16384)}; ram=[bytes(16384),bytes(16384)]; st=dict(bank=0,rom=0)
def bank(b): banks[st["bank"]]=get(0x4000,16384); put(0x4000,banks[b]); st["bank"]=b
def rom(a):      # what 0x0000 (4: RAM) and 0xC000 (8: RAM) show; writes under a ROM are not kept here
    for bit,at,i,r in ((4,0,0,low),(8,0xC000,1,page)):
        if (a^st["rom"])&bit:
            if a&bit: put(at,ram[i])
            else: ram[i]=get(at,16384); put(at,r)
    st["rom"]=a
low=bytes(16384); put(0xC000,page)
def ret(): sp=m.sp; m.pc=mem[sp]|mem[sp+1]<<8; m.sp=sp+2&65535
def go(pc,stop):
    m.pc=pc; n=0; traps={k["bank_in"],k["bank_out"],k["b_rom"],*stop}
    for a in traps: m.set_breakpoint(a)
    while True:
        m.ticks_to_stop=10**6; m.run(); n+=1
        if m.pc==k["bank_in"]: bank(m.af>>8); ret()
        elif m.pc==k["bank_out"]: bank(0); ret()
        elif m.pc==k["b_rom"]: rom(m.af>>8); ret()
        elif m.pc in stop:
            for a in stop: m.clear_breakpoint(a)
            return
        elif n>400: print("STUCK at",hex(m.pc)); sys.exit(1)
i=page.find(bytes([0])); m.sp=0x9000
# what the interrupts need
src=s["cl_i"]; put(0x9B30,get(src,s["cl_e"]-0x9B30))
go(s["ci_tab"],{s["C_ORG"]}); print("the beginning ran; bank",hex(st["bank"]),"GO",mem[s["C_GO"]])
banks[st["bank"]]=get(0x4000,16384)
# holes
adr=[[b+8+((y+4)>>3)*80+((y+4)&7)*0x800 for y in range(88)] for b in M.buffers()]; bad=0; free=[(0xC6,0x40+3*i) for i in range(21)]+[(0xC7,M.LIST+3*i) for i in range(8)]+[(0,0xAA+3*i) for i in range(4)]; mask={0:0x88,1:0x08,2:0x80}
for n in range(45):
    if M.holed(2*n):
        b,p=free.pop(0); d=banks[b][(p<<8)-0x4000:][:768] if b else get(p<<8,768); w=bytearray(768)
        for j,(x,y,c) in enumerate(M.holes(2*n)):
            a=adr[n%3][y]+(x>>2)&65535; q=j*3; k3=~(mask[c]>>(x&3))&255; w[q:q+3]=bytes((a&255,a>>8,k3) if not j&1 else (k3,a&255,a>>8))
        e=[j for j in range(255) if d[3*j:][:3]!=w[3*j:][:3]]; bad+=len(e)
        if e and bad==len(e): print("pose",n,"wrong holes",len(e),e[:6],d[:9].hex(),bytes(w[:9]).hex())
print("holes wrong:",bad); rom_ok=lambda: get(0xC000,16384)==page; print("nothing written to the ROM:",rom_ok())
# pictures
C7=banks[0xC7]; rec=[0,65535]+[65536//d for d in range(2,128)]; T=lambda p,o=0:C7[(p<<8)-0x4000+o:][:128]
print("REC",T(M.REC)==bytes(v&255 for v in rec),T(M.REC+1)[1:]==bytes(v>>8 for v in rec)[1:],"XB",T(M.XB)==bytes(-(x>>2)&255 for x in range(128)))
t=M.T_IN; wrong=0; first=None
for num in range(int(sys.argv[1]) if len(sys.argv)>1 else 799):
    go(s["c_go"],{s["cg_z"]}); rom(12); n=(M.pose(t)//2); r=ram; scr={0:get(0,16384),0xC000:get(0xC000,16384)}; want=M.cube(t); e=0
    for y in range(88):
        a=adr[n%3][y]; d=scr[a&0xC000][(a&0x3FFF):][:25]; g=[((d[x>>2]>>(7-(x&3))&1)|(d[x>>2]>>(3-(x&3))&1)<<1) for x in range(100)]; e+=g!=want[y]
    if e and wrong<6: y=next(y for y in range(88) if [((scr[adr[n%3][y]&0xC000][(adr[n%3][y]&0x3FFF)+(x>>2)]>>(7-(x&3))&1)|(scr[adr[n%3][y]&0xC000][(adr[n%3][y]&0x3FFF)+(x>>2)]>>(3-(x&3))&1)<<1) for x in range(100)]!=want[y]); a=adr[n%3][y]; d=scr[a&0xC000][a&0x3FFF:][:25]; print('  t',t,'pose',n,'lines',e,'first',y,'x',[(x,(d[x>>2]>>(7-(x&3))&1)|(d[x>>2]>>(3-(x&3))&1)<<1,want[y][x]) for x in range(100) if ((d[x>>2]>>(7-(x&3))&1)|(d[x>>2]>>(3-(x&3))&1)<<1)!=want[y][x]][:8],'holes',mem[s['C_HR']],M.launched(t))
    if e and first is None: first=(t,n,e)
    wrong+=e>0; rom(0); mem[s["C_Q"]]=0; t+=2
print("pictures",num+1,"wrong",wrong,first)

# the dots, frame by frame
rom(0); bank(0); gt=0x97A0; scr=bytearray(16384); ram[0]=bytes(16384); w=0; f1=None; sw=0; s1=None; m.set_memory_block(0,bytes(16384))
for t in range(M.ONE-40,int(sys.argv[2]) if len(sys.argv)>2 else 10700):
    put(gt,(t&255,t>>8)); m.sp=0x8F00; put(0x8F00,(0,0x8E)); go(s["dots"],{0x8E00}); d=ram[0]
    g={(4*b+x,y) for y in range(96) for b in range(80) for x in range(4) if d[0x400+(y>>3)*80+(y&7)*0x800+b]>>(7-x)&1}; e=g!=M.dots(t); w+=e
    a=(t+1&15)*16; q={(x,y+8) for x,y in zip(get(s["SPX"]+a,16),get(s["SPY"]+a,16)) if y<240}; e=q!=M.sprites(t+1); sw+=e   # seen a frame later
    if e and s1 is None: s1=(t,sorted(q),sorted(M.sprites(t+1)))
    if g!=M.dots(t) and f1 is None: f1=(t,len(g),sorted(g)[:4],sorted(M.dots(t))[:4])
z=get(s["SPX"],512)
for t in range(M.F_OUT,M.F_OUT+40): put(gt,(t&255,t>>8)); m.sp=0x8F00; put(0x8F00,(0,0x8E)); put(s["SPX"],bytes(512)); go(s["dots"],{0x8E00}); sw+=any(get(s["SPX"],512))   # the next part's code is there
print("dots: frames wrong",w,f1,"sprites:",sw,s1)
ok=not bad and not wrong and w<=30 and sw==0 and rom_ok(); print("[hwcubez]","VERIFIED" if ok else "DIVERGED"); sys.exit(not ok)
