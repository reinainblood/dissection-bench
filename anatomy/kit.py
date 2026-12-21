"""Specimen construction kit: fill shapes with particles, bond neighbours, tether organs, write one JSON the engine loads."""
import json, numpy as np
from scipy.spatial import cKDTree

class Body:
    def __init__(s, spacing, seed):
        s.h=float(spacing); s.rng=np.random.default_rng(seed); s.organs=[]; s.idx={}; s.mats=[]; s.midx={}
        s.X=[]; s.O=[]; s.R=[]; s.T=[]; s.F=[]; s.n=0; s.B=[]; s.fixed=[]; s.feats={}
    def mat(s,name,k,brk,ten): s.midx[name]=len(s.mats); s.mats.append(dict(k=k,brk=brk,ten=ten)); return s.midx[name]
    def organ(s,name,color,hard,squeeze,push,clear=0.0,gloss=0.6,noise=0.25,fluid=False,min_px=0,hair=0.0,hairy=0.0,hair_color=None):
        s.idx[name]=len(s.organs); s.organs.append(dict(name=name,color=list(color),clear=clear,gloss=gloss,noise=noise,hard=hard,squeeze=squeeze,push=push,fluid=fluid,min_px=min_px,hair=float(hair),hairy=float(hairy),hair_color=list(hair_color or [c*1.15 for c in color]))); return s.idx[name]
    def feat(s,name): s.feats.setdefault(name,len(s.feats)+1); return s.feats[name]
    def put(s,organ,pts,r=None,tint=1.0,feat=None,jit=0.06):
        pts=np.asarray(pts,float).reshape(-1,3); m=len(pts); pts=pts+s.rng.uniform(-jit,jit,(m,3))*s.h; a=np.arange(s.n,s.n+m); s.n+=m
        s.X.append(pts); s.O.append(np.full(m,s.idx[organ])); s.R.append(np.full(m,(0.56*s.h if r is None else r))); s.T.append(np.clip(np.broadcast_to(np.asarray(tint,float),(m,))*128,1,255)); s.F.append(np.full(m,s.feat(feat) if feat else 0)); return a
    def grid(s,lo,hi,h=None):
        h=h or s.h; lo=np.asarray(lo,float); hi=np.asarray(hi,float); a=h*1.0
        g=[np.arange(lo[k],hi[k]+a,a) for k in range(3)]; P=np.stack(np.meshgrid(*g,indexing='ij'),-1).reshape(-1,3); i=((P[:,2]-lo[2])/a).round().astype(int)%2; P[:,0]+=i*a/2; P[:,1]+=i*a/2; return P
    def thin(s,P,h,keep=None):
        """blue-noise thinning: greedy, in random order, no two kept points closer than h; `keep` points are already taken"""
        P=np.asarray(P); o=s.rng.permutation(len(P)); P=P[o]; t=cKDTree(P); ok=np.ones(len(P),bool)
        if keep is not None and len(keep): d,_=cKDTree(keep).query(P); ok&=d>h
        nb=t.query_ball_point(P,h)
        for i in range(len(P)):
            if ok[i]:
                for j in nb[i]:
                    if j>i: ok[j]=False
        return P[ok]
    def surface(s,f,lo,hi,depth,h=None,over=7):
        """evenly spaced points on the level set f = -depth"""
        h=h or s.h; lo=np.asarray(lo,float)-h; hi=np.asarray(hi,float)+h; n=int(np.prod((hi-lo)/h)*over*.9)+200; P=s.rng.uniform(lo,hi,(min(n,900000),3)); d=f(P)+depth; P=P[np.abs(d)<1.3*h]
        for _ in range(5):
            d=f(P)+depth; e=1.0; G=np.stack([(f(P+np.eye(3)[k]*e)-f(P-np.eye(3)[k]*e))/(2*e) for k in range(3)],1); P=P-G*(d/np.maximum((G*G).sum(1),.05))[:,None]
        P=P[np.abs(f(P)+depth)<.12*h]; return s.thin(P,.90*h)
    def fill(s,organ,f,lo,hi,h=None,skin=True,**kw):
        h=h or s.h; A=s.surface(f,lo,hi,.5*h,h) if skin else np.zeros((0,3)); lo=np.asarray(lo,float); hi=np.asarray(hi,float); P=s.rng.uniform(lo-h,hi+h,(min(1200000,int(np.prod((hi-lo)/h+2)*14)),3)); P=P[f(P)<(-1.1*h if skin else -.4*h)]; return s.put(organ,np.r_[A,s.thin(P,.88*h,A if len(A) else None)],jit=0.02,**kw)
    def shell(s,organ,f,lo,hi,layers=1,h=None,**kw):
        h=h or s.h; A=np.zeros((0,3))
        for k in range(layers): B=s.surface(f,lo,hi,(.5+.85*k)*h,h); A=np.r_[A,B]
        return s.put(organ,A,jit=0.02,**kw)
    def pts(s): return np.concatenate(s.X)
    def mesh(s,a,mat,reach=1.62,X=None,cap=14):
        X=s.pts() if X is None else X; a=np.asarray(a); t=cKDTree(X[a]); p=t.query_pairs(reach*s.h,output_type='ndarray')
        if len(p): s.B.append(np.c_[a[p[:,0]],a[p[:,1]],np.full(len(p),s.midx[mat])])
        return len(p)
    def tie(s,a,b,mat,reach=1.9,p=1.0,k=3,X=None):
        X=s.pts() if X is None else X; a=np.asarray(a); b=np.asarray(b)
        if len(a)==0 or len(b)==0: return 0
        d,j=cKDTree(X[b]).query(X[a],k=min(k,len(b)),distance_upper_bound=reach*s.h); d=np.atleast_2d(d.T).T if d.ndim==1 else d; j=j.reshape(len(a),-1); d=d.reshape(len(a),-1)
        i,c=np.nonzero(np.isfinite(d)); keep=s.rng.random(len(i))<p; i,c=i[keep],c[keep]; s.B.append(np.c_[a[i],b[j[i,c]],np.full(len(i),s.midx[mat])]); return len(i)
    def tube(s,organ,path,radius,h=None,solid=True,**kw):
        """path: (m,3) polyline, radius scalar or per-vertex. Returns ids and the arclength of each particle."""
        path=np.asarray(path,float); seg=np.linalg.norm(np.diff(path,axis=0),axis=1); S=np.r_[0,np.cumsum(seg)]; h=h or s.h; n=max(2,int(round(S[-1]/(h*0.9)))+1); t=np.linspace(0,S[-1],n)
        C=np.c_[[np.interp(t,S,path[:,k]) for k in range(3)]].T; R=np.interp(t,S,np.broadcast_to(np.asarray(radius,float),(len(path),))); D=np.gradient(C,axis=0); D/=np.linalg.norm(D,axis=1)[:,None]+1e-9
        P=[];A=[]
        u=np.array([0.,0,1]) if abs(D[0,2])<0.8 else np.array([1.,0,0])
        for q in range(n):
            u=u-D[q]*(u@D[q]); u/=np.linalg.norm(u)+1e-9; v=np.cross(D[q],u)
            rr=R[q]-0.5*h; rings=[rr] if rr>0.3*h else [0.0]
            if solid and rr>0.3*h: rings+= [x for x in np.arange(rr-0.95*h,0.25*h,-0.95*h)]+([0.0] if rr>0.75*h else [])
            for x in rings:
                m=1 if x<=0.25*h else max(3,int(round(2*np.pi*x/h))); o=(q%2)*np.pi/m
                for e in range(m): P.append(C[q]+x*(np.cos(o+2*np.pi*e/m)*u+np.sin(o+2*np.pi*e/m)*v)); A.append(t[q])
        return s.put(organ,P,jit=0.04,**kw),np.array(A)
    def save(s,path,truth):
        X=s.pts(); B=np.concatenate(s.B).astype(int); lo=np.minimum(B[:,0],B[:,1]); hi=np.maximum(B[:,0],B[:,1]); key=lo*s.n+hi; _,u=np.unique(key,return_index=True); u.sort(); B=np.c_[lo,hi,B[:,2]][u]; B=B[B[:,0]!=B[:,1]]; B=B[np.lexsort((B[:,1],B[:,0]))]
        r=np.concatenate(s.R); z=X[:,2]-0.9*r; X=X.copy(); X[:,2]-=min(0,z.min())
        d=dict(organs=s.organs,mats=s.mats,x=np.round(X.reshape(-1),2).tolist(),r=np.round(r,2).tolist(),organ=np.concatenate(s.O).astype(int).tolist(),tint=np.concatenate(s.T).astype(int).tolist(),feat=np.concatenate(s.F).astype(int).tolist(),bi=B[:,0].tolist(),bj=B[:,1].tolist(),bm=B[:,2].tolist(),fixed=[int(i) for i in s.fixed])
        json.dump(d,open(path,'w'),separators=(',',':')); truth=dict(truth,feats=s.feats,organs=[o['name'] for o in s.organs],particles=s.n,bonds=len(B)); json.dump(truth,open(path.replace('.json','.truth.json'),'w'),indent=1); return truth

def ell(P,c,a): q=(P-np.asarray(c,float))/np.asarray(a,float); r=np.linalg.norm(q,axis=1); return (r-1)*min(a)
def cap(P,a,b,ra,rb=None):
    a=np.asarray(a,float); b=np.asarray(b,float); rb=ra if rb is None else rb; d=b-a; t=np.clip(((P-a)@d)/(d@d),0,1); return np.linalg.norm(P-(a+t[:,None]*d),axis=1)-(ra+(rb-ra)*t)
def profile(P,xs,rs,sq=1.0,cy=0.0,cz=0.0):
    """body of revolution along x with radius table; sq flattens z"""
    r=np.interp(P[:,0],xs,rs); return np.sqrt((P[:,1]-cy)**2+((P[:,2]-cz)/sq)**2)-r
