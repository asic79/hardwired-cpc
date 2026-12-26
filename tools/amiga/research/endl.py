import pickle,zlib,os,numpy as np
def load(A):
    p=f"lat2/frames_{A}.pkl"; i=p+".idx"; f=open(p,"rb")
    if os.path.exists(i): d=pickle.load(open(i,"rb"))
    else:
        d={}
        while True:
            at=f.tell()
            try: n=pickle.load(f)[0]
            except EOFError: break
            d[n]=at
        pickle.dump(d,open(i,"wb"))
    def fr(n): f.seek(d[n]); _,s,z=pickle.load(f); return np.frombuffer(zlib.decompress(z),np.uint16).reshape(s)[18:274,20:340]
    return d,fr
