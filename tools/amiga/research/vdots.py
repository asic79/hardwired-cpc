# the ball of dots and the hand in the recording: what changes against the still valley, every 40 frames
s=open("cache/ref/vf2.py").read(); s=s.replace("if t>18450: break","if t>20345: break\n    if t<18380 or (t-18380)%4: continue"); exec(s[:s.index("full=g(17790)")])
from PIL import Image,ImageDraw
base=None; T=sorted(V); full=g(T[0]).copy()
pick=list(range(18400,20340,80)); S=Image.new("RGB",(6*330,5*275))
for i,t in enumerate(pick[:30]):
    t-= (t-18380)%4; v=g(t); S.paste(Image.fromarray((np.dstack([v>>8,v>>4&15,v&15])*17).astype(np.uint8)),(i%6*330,i//6*275+12)); ImageDraw.Draw(S).text((i%6*330,i//6*275),f"{t}",fill="yellow")
S.save("cache/ref/vdots.png")
for t in pick:
    t-=(t-18380)%4; v=g(t); d=v!=full; yy,xx=np.nonzero(d); print(t,int(d.sum()),(xx.min(),xx.max(),yy.min(),yy.max()) if len(xx) else None,len(np.unique(v[d])),end=" | ")
