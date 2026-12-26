import pickle,os,zlib,numpy as np
P="lat2/frames.pkl"; I=P+".idx"
def index():
    if os.path.exists(I): return pickle.load(open(I,"rb"))
    d={}; f=open(P,"rb")
    while True:
        at=f.tell()
        try: t=pickle.load(f)
        except EOFError: break
        d[t[0]]=at
    pickle.dump(d,open(I,"wb")); return d
D=index(); H=open(P,"rb")
def frame(n): H.seek(D[n]); _,s,z=pickle.load(H); return np.frombuffer(zlib.decompress(z),np.uint16).reshape(s)
def rgb(a): a=a.astype(int); return (np.stack([a>>8,a>>4&15,a&15],-1)*17).astype(np.uint8)
