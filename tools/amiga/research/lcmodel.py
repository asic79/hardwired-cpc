# the light cubes' exact 3D per frame (index i of mem.npy; picture = frame 23054 + i)
import numpy as np
M=np.load("lat2/mem.npy").astype(float); K=354.
X=np.array([(1,1,-1),(1,-1,-1),(-1,-1,-1),(-1,1,-1),(1,1,1),(1,-1,1),(-1,-1,1),(-1,1,1)],float); XS=X*np.array([1,1,-1])
FACES=[(0,1,2,3),(4,5,6,7),(0,1,5,4),(2,3,7,6),(1,2,6,5),(0,3,7,4)]
raw=lambda i,a,n=3:M[i,(a-0x72800)//2:][:n]
def rot(ax,c,s):
    R=np.eye(3); a,b=[(1,2),(2,0),(0,1)][ax]; R[a,a]=R[b,b]=c; R[a,b]=-s; R[b,a]=s; return R
px=lambda V:np.stack([159.98+249.44*V[...,0]/(V[...,2]+5.63),127.92+249.44*V[...,1]/(V[...,2]+5.63)],-1)
def RB(i): a=raw(i,0x72890,2)/32767; b=raw(i,0x72894,2)/32767; return rot(1,b[0],-b[1])@rot(0,a[0],-a[1])
def RS(i):
    al,ga=np.deg2rad(raw(i,0x72d8c,1)[0]/4),np.deg2rad(raw(i,0x72d94,1)[0]/4); R=np.eye(3)
    for a,t in ((2,ga),(0,al),(1,al)): R=rot(a,np.cos(t),np.sin(t))@R
    return R
SIZE=.27
def scene(i,size=None):
    """-> big cube's corners, small cube's (both in the big one's frame), light, camera there, RB"""
    R=RB(i); L=raw(i+2,0x72f5e)/K; L=R.T@L; C=R.T@np.array([0,0,-5.63]); return X,XS*(size or SIZE)@RS(i).T+raw(i,0x72d6c)/K,L,C,R
if __name__=="__main__":
    P=M[:,(0x72dbc-0x72800)//2:][:,:32].reshape(-1,16,2); J=list(range(700,1880,31))
    for K_,s in [(k,s) for k in (310,318,325,335,345,354) for s in np.arange(.24,.4,.02)]: e=[np.abs(px((XS*s@RS(i).T+raw(i,0x72d6c)/K_)@RB(i).T)-P[i,8:]) for i in J]; print(K_,round(s,2),np.mean(e).round(2),np.max(e).round(1),end=" | ")
