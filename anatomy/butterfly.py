"""Fixed head of an adult Bicyclus anynana, lying with the front of the head up, left eye at -x, right eye at +x.
Layers from outside in, as the film shows them: cream eye cuticle with a black back rim; maroon retina (ommatidia on their basement membrane);
white optic lobe. Between the eyes: brown head capsule, air tubes, central brain. Proportions measured on film frames 1:52, 2:43, 4:52 and 5:49."""
import json, numpy as np
from scipy.spatial import cKDTree
from kit import *
SIDES=(('left',-1),('right',1))
PIG={'maroon':(.25,.10,.08),'orange':(.74,.33,.11)}
# stiffness, break strain, mN per unit strain per bond
MATS=dict(cut=(.85,.34,2.2),eyec=(.92,1.1,.8),seam=(.6,.30,.25),fron=(.92,1.3,1.1),suture=(.45,.30,.35),limb=(.85,1.0,.9),socket=(.4,.32,.25),adhc=(.08,.28,.035),ret=(.85,1.5,.06),rseam=(.5,.35,.03),adhr=(.12,.36,.020),
    brain=(.75,.95,.16),stalk=(.6,.66,.12),nerve=(.08,.25,.02),trach=(.7,.8,.10),hook=(.10,.40,.015),slip=(.04,.30,.008),gut=(.7,1.4,.10))
FLAT=.2
RC,RR_=.70,.50
RPUSH=4
TIE=dict(adhc=.25,adhr=.65)
BRAIN=['optic_lobe_left','central_brain','optic_lobe_right']
def draw(seed):
    g=np.random.default_rng(seed); u=g.uniform
    return dict(scale=round(float(u(.92,1.08)),3),yaw=round(float(u(-18,18)),1),soft=round(float(u(.88,1.12)),3),offset=(round(float(u(-350,350))),round(float(u(-350,350)))),
        pigment=[('maroon','maroon'),('orange','orange'),('maroon','orange'),('orange','maroon')][int(g.choice(4,p=[.3,.2,.25,.25]))],
        nodule=str(g.choice(['none','optic_lobe_left','optic_lobe_right','central_brain'])),lobes=round(float(u(.88,1.04)),3),central=round(float(u(.82,1.16)),3))
def wob(P,g,amp,L,n=7):
    """smooth random field, for living outlines"""
    f=np.zeros(len(P))
    for _ in range(n): k=g.normal(0,1,3); k/=np.linalg.norm(k); f+=np.sin(P@k*(2*np.pi/(L*g.uniform(.7,1.4)))+g.uniform(0,6.28))
    return f*amp/np.sqrt(n)
def web(b,X,a,H,mat,reach=1.55):
    """bond neighbours in tissue whose grain size varies"""
    a=np.asarray(a); p=cKDTree(X[a]).query_pairs(reach*H[a].max(),output_type='ndarray'); i,j=a[p[:,0]],a[p[:,1]]; m=np.linalg.norm(X[i]-X[j],axis=1)<reach*.5*(H[i]+H[j]); b.B.append(np.c_[i[m],j[m],np.full(m.sum(),b.midx[mat])])
def flakes(b,X,a,mat,seam,reach,cy,cz,cut):
    """a sheet that splits along a few lines running from the rim to the pole of the eye, as fixed cuticle and retina do"""
    a=np.asarray(a); p=cKDTree(X[a]).query_pairs(reach,output_type='ndarray'); an=np.degrees(np.arctan2(X[a][:,2]-cz,X[a][:,1]-cy))%360; w=6*np.sin(X[a][:,0]/(45+.1*abs(cut[0]))); k=np.searchsorted(np.sort(np.asarray(cut)%360),(an+w)%360)%len(cut); same=k[p[:,0]]==k[p[:,1]]
    for m,n in ((same,mat),(~same,seam)): b.B.append(np.c_[a[p[m,0]],a[p[m,1]],np.full(m.sum(),b.midx[n])])
def solid(b,f,lo,hi,h,core=1.45):
    """fine skin, coarser inside"""
    A=b.surface(f,lo,hi,.5*h,h); g=b.rng; V=g.uniform(lo,hi,(200000,3)); V=V[f(V)<-1.45*h]; V=b.thin(V,.90*core*h,A); return np.r_[A,V],np.r_[np.full(len(A),h),np.full(len(V),core*h)]
def build(path,seed=1,scale=1.0,yaw=0.0,soft=1.0,pigment=('maroon','maroon'),nodule='optic_lobe_left',lobes=1.0,central=1.0,offset=(0,0),spacing=31):
    S=scale; b=Body(spacing*S,seed); h=b.h; g=b.rng; hr=1.30*h
    for n,(k,brk,ten) in MATS.items(): b.mat(n,k,brk*(soft if n in('brain','stalk') else 1),ten)
    CUT=dict(hard=9,squeeze=.65,push=10)
    b.organ('antennae',(.50,.37,.20),8,.75,12,gloss=.4,hair=20,hairy=.25)
    b.organ('frons',(.40,.27,.16),gloss=.55,noise=.6,hair=75,hairy=.35,hair_color=(.80,.74,.60),**CUT); b.organ('head_capsule',(.28,.175,.095),gloss=.6,noise=.5,hair=45,hairy=.12,hair_color=(.75,.68,.52),**CUT)
    for n,_ in SIDES: b.organ('eye_cuticle_'+n,(.74,.67,.49),gloss=.55,noise=.12,**CUT)
    for (n,_),p in zip(SIDES,pigment): b.organ('retina_'+n,PIG[p],.9,.5,RPUSH,gloss=.25,noise=.55)
    b.organ('tracheae',(.93,.95,.97),.5,.6,9,gloss=1.0,noise=.15); b.organ('oesophagus',(.72,.62,.38),.8,.5,6)
    b.organ('gas_bubbles',(.80,.92,.92),.2,.9,50,clear=.16,gloss=1.0,noise=0.0)
    BR=dict(hard=.75,squeeze=.40,push=4.6,gloss=.40,noise=.10)
    for n in BRAIN: b.organ(n,(.93,.92,.87) if n!='central_brain' else (.92,.90,.83),**BR)
    cz=456*S; xr=335*S; ax,ry,rz=565*S,485*S,450*S
    def dome(s_,d=0.0,sh=1.0):
        """full, blunt half dome on the rim plane, shrunk by d"""
        def f(P): q=np.abs(np.c_[(s_*P[:,0]-xr)/((ax-d)),P[:,1]/((ry-d)*sh),(P[:,2]-cz)/((rz-d)*sh)]); rho=np.hypot(q[:,1],q[:,2]); return ((q[:,0]**2.5+rho**2.5)**.4-1)*(rz-d)
        return f
    ids={}; lobe_half=[]; HS=[]
    for n,s_ in SIDES:
        lo=np.array([min(s_*xr,s_*(xr+ax)),-ry,0]); hi=np.array([max(s_*xr,s_*(xr+ax)),ry,2*rz+10*S]); D=dome(s_)
        A=b.surface(D,lo,hi,.5*h); A=A[s_*A[:,0]>xr+.1*h]; ring=[]      # black back of the eye: an annulus on the rim plane
        for rr in (1-.5*h/rz,):
            m=int(2*np.pi*(ry+rz)/2*rr/(.95*h)); t=np.linspace(0,2*np.pi,m,endpoint=False)+g.uniform(0,.1); ring.append(np.c_[np.full(m,s_*(xr-.45*h)),ry*rr*np.cos(t),cz+rz*rr*np.sin(t)])
        ring=np.concatenate(ring); P=np.r_[A,ring]; an=np.arctan2(P[:,2]-cz,P[:,1]); u=s_*P[:,0]-xr; w=(38+26*np.sin(2*an+s_)+14*np.sin(5*an))*S; tint=np.where(u<w,.11,np.where(u<w+.8*h,.55,1.0))
        ids['cut_'+n]=b.put('eye_cuticle_'+n,P,r=RC*h,tint=tint,jit=.02)
        R=[]; k0=.5*h+.5*(h+hr)*.92
        for k in (k0,k0+.90*hr): Q=b.surface(D,lo,hi,k,hr); R.append(Q[s_*Q[:,0]>xr+.45*hr])
        ids['ret_'+n]=b.put('retina_'+n,np.concatenate(R),r=RR_*hr,jit=.05,feat='retina_'+n)
        dl=k0+.90*hr+.45*hr+.40*h; L=dome(s_,dl,lobes); rl=(ry-dl)*lobes; lobe_half.append(rl)
        def lobe(P,L=L,s_=s_):
            x=s_*P[:,0]-xr; w=np.random.default_rng([seed,40+s_]); med=np.clip((150*S-x)/(150*S),0,1.3); rr=np.hypot(P[:,1],(P[:,2]-cz)*ry/rz); return np.maximum(np.maximum(L(P),rr-rl*(1-.42*med**2)),18*S-x)+np.maximum(0,wob(P,w,13*S,210*S))
        Q,hq=solid(b,lobe,lo,hi,h); ids['lobe_'+n]=b.put('optic_lobe_'+n,Q,r=.56*hq,jit=.02); HS.append(hq)
    CEN=central*S
    def cen(P): return np.minimum(ell(P,(0,-10*S,cz+5*S),(285*S,250*CEN,225*S)),np.minimum(ell(P,(-115*S,20*S,cz+50*S),(165*S,222*CEN,205*S)),ell(P,(115*S,20*S,cz+50*S),(165*S,222*CEN,205*S))))+np.maximum(0,wob(P,np.random.default_rng([seed,50]),10*S,190*S))
    st=lambda P: np.maximum(np.hypot(P[:,1],P[:,2]-cz)-155*S,np.abs(P[:,0])-385*S)
    X=b.pts(); lob=np.r_[ids['lobe_left'],ids['lobe_right']]; occ=cKDTree(X[lob]); lo,hi=(-400*S,-330*S,130*S),(400*S,330*S,780*S)
    f=lambda P: np.minimum(cen(P),st(P)); C,hc=solid(b,f,lo,hi,h); m=occ.query(C)[0]>.85*h; C,hc=C[m],hc[m]; ids['cen']=b.put('central_brain',C,r=.56*hc,jit=.02); HS.append(hc)
    # head capsule between the eyes: a tube; its front is the plate that becomes the window
    cf=lambda P: (np.hypot(P[:,1]/(425*S),(P[:,2]-cz)/(400*S))-1)*400*S
    W=b.surface(cf,(-xr+.6*h,-430*S,0),(xr-.6*h,430*S,900*S),.5*h); W=W[np.abs(W[:,0])<xr-.85*h]; top=W[:,2]>cz+(150+18*np.sin(W[:,0]/(70*S)))*S
    ids['frons']=b.put('frons',W[top],r=.76*h,jit=.02); ids['cap']=b.put('head_capsule',W[~top],r=.62*h,jit=.02)
    # food pipe under the brain, held at the neck opening
    ids['oes'],_=b.tube('oesophagus',[(0,-395*S,cz-240*S),(0,-200*S,cz-262*S),(5*S,60*S,cz-262*S),(0,395*S,cz-200*S)],30*S)
    # antennae from sockets on the upper edge of the capsule
    ant=[]
    for s_ in (-1,1):
        p=[(s_*120*S,430*S,cz+95*S),(s_*170*S,560*S,cz+110*S),(s_*300*S,850*S,cz-60*S),(s_*(520+g.uniform(-60,60))*S,1250*S,120*S),(s_*(900+g.uniform(-90,90))*S,1650*S,40*S),(s_*1350*S,(1900+g.uniform(-80,80))*S,36*S)]
        a,t=b.tube('antennae',p,[30*S,24*S,20*S,18*S,18*S,20*S],r=.62*h); b.T[-1]=np.clip(np.where(np.mod(t,120*S)<34*S,1.7,.95)*128,1,255); ant.append(a)
    # air tubes: silvery branching tufts lying on the brain and round the stalks
    X=b.pts(); br=np.r_[lob,ids['cen']]; tb=cKDTree(X[br]); sol=cKDTree(X); tufts=[]
    def skin(x,y):
        q=X[br]; m=np.hypot(q[:,0]-x,q[:,1]-y)<1.0*h; return q[m][:,2].max() if m.any() else None
    nt=int(g.integers(4,7)); spots=[(-.9,.35),(.85,.3),(-.45,-.8),(.5,-.9),(-.1,.5),(.25,-.1)]
    for k in range(nt):
        sx,sy=spots[k]; x0,y0=sx*255*S+g.normal(0,14)*S,sy*135*S+g.normal(0,20)*S; way=[]
        a=np.arctan2(sy,sx*.3)+g.uniform(-.5,.5)
        for q in range(int(g.integers(5,9))):
            z=skin(x0,y0)
            if z is None: break
            way.append((x0,y0,z+.95*h)); a+=g.normal(0,.35); x0+=np.cos(a)*.95*h; y0+=np.sin(a)*.95*h
        if len(way)<3: continue
        P=[np.array(way)]
        for q in (1,len(way)//2):
            sd=a+g.choice([-1,1])*g.uniform(.8,1.5); e=np.array(way[q]); P.append(np.array([e+np.array([np.cos(sd)*j*.8*h,np.sin(sd)*j*.8*h,.35*h*j]) for j in range(1,4)]))
        P=np.concatenate(P); P=P[sol.query(P)[0]>.60*h]; tufts.append(b.put('tracheae',P,r=.42*h,jit=.08))
    # melanised nodule: a dark capsule of blood cells in the brain surface
    if nodule!='none':
        a=ids['cen'] if nodule=='central_brain' else ids['lobe_'+nodule.split('_')[-1]]; s_=0 if nodule=='central_brain' else (-1 if nodule.endswith('left') else 1)
        c=np.array([g.uniform(-90,90)*S,g.uniform(-60,70)*S,0]) if s_==0 else np.array([s_*(xr+g.uniform(170,260)*S),g.uniform(-110,110)*S,0]); q=X[a]; m=np.hypot(*(q[:,:2]-c[:2]).T)<1.0*h; c[2]=q[m][:,2].max()-.4*h
        near=a[np.linalg.norm(q-c,axis=1)<(62*S)]; T0=np.concatenate(b.T); F0=np.concatenate(b.F); T0[near]=np.clip(128*g.uniform(.10,.24,len(near)),1,255); F0[near]=b.feat('nodule_'+nodule); b.T=[T0]; b.F=[F0]
    # a soft head rests on a flattened patch, not on two points
    zf=130*S
    for q in range(len(b.X)): x=b.X[q]; lowp=x[:,2]<zf; x[lowp,2]=zf-(zf-x[lowp,2])*FLAT
    dz=min((x[:,2]-.9*r).min() for x,r in zip(b.X,b.R))-.2
    for q in range(len(b.X)): b.X[q][:,2]-=dz
    M=lambda a,m,**k: b.mesh(a,m,X=X,**k); T=lambda *a,**k: b.tie(*a,X=X,**k); X=b.pts(); H=np.full(b.n,h); H[lob[:len(HS[0])]]=HS[0]; H[lob[len(HS[0]):]]=HS[1]; H[ids['cen']]=HS[2]
    zc=.5*(X[lob][:,2].max()+X[lob][:,2].min())
    for q,(n,_) in enumerate(SIDES):
        r_=np.random.default_rng([seed,60+q]); flakes(b,X,ids['cut_'+n],'eyec','seam',1.62*h,0,zc,[35+r_.uniform(-14,14),147+r_.uniform(-14,14),270+r_.uniform(-20,20)]); flakes(b,X,ids['ret_'+n],'ret','rseam',1.62*1.3*h,0,zc,[50+r_.uniform(-14,14),132+r_.uniform(-14,14),270+r_.uniform(-20,20)]); web(b,X,ids['lobe_'+n],H,'brain')
    web(b,X,ids['cen'],H,'brain'); M(ids['frons'],'fron'); M(ids['cap'],'cut'); T(ids['frons'],ids['cap'],'suture',reach=1.6,k=2); M(ids['oes'],'gut')
    for n,s_ in SIDES:
        c,r,l=ids['cut_'+n],ids['ret_'+n],ids['lobe_'+n]
        T(r,c,'adhc',p=TIE['adhc'],k=1,reach=1.6); T(l,r,'adhr',p=TIE['adhr'],k=1,reach=1.7); T(l,ids['cen'],'stalk',reach=1.7,k=4)
        T(c,ids['cap'],'suture',reach=2.0,k=2); T(c,ids['frons'],'suture',reach=2.0,k=1,p=.6)
    for a in ant: M(a,'limb',reach=1.9); T(a[:3],ids['cap'],'socket',reach=2.4,k=2); T(a[:2],ids['cen'],'nerve',reach=9,k=1)
    for a in tufts: M(a,'trach',reach=1.8); T(a,br,'hook',reach=1.7,k=1,p=.7)
    T(ids['oes'][:12],ids['cap'],'gut',reach=2.4,k=2); T(ids['oes'][-12:],ids['cap'],'gut',reach=2.4,k=2); T(ids['oes'],ids['cen'],'slip',reach=2.2,k=1,p=.10); T(ids['cen'],ids['cap'],'hook',reach=6,k=1,p=.03)
    # gas bubbles on the floor of the dish, as in the film; loose, and clear of the head and of the finishing drop
    q=g.uniform((-4200,-3200),(4200,3200),(150,2)); q=q[(np.hypot(*(q-offset).T)>1550*S)&(np.hypot(q[:,0]-2500,q[:,1]+2000)>1300)]-offset; a_=np.radians(yaw); q=np.c_[np.cos(a_)*q[:,0]+np.sin(a_)*q[:,1],-np.sin(a_)*q[:,0]+np.cos(a_)*q[:,1]]; br_=g.uniform(11,21,len(q)); b.put('gas_bubbles',np.c_[q,br_*.9+.2],r=br_,jit=0)
    # truth of the size ratio, from the brain itself, seen from above
    def dv(a,lo_,hi_): q=X[a]; q=q[(np.abs(q[:,0])>=lo_)&(np.abs(q[:,0])<hi_)]; return np.ptp(q[:,1])+1.1*h
    ratio=.5*sum(dv(ids['lobe_'+n],0,1e9) for n,_ in SIDES)/dv(ids['cen'],0,60*S)
    a=np.radians(yaw); c,si=np.cos(a),np.sin(a)
    for q in range(len(b.X)): x=b.X[q]; b.X[q]=np.c_[c*x[:,0]-si*x[:,1]+offset[0],si*x[:,0]+c*x[:,1]+offset[1],x[:,2]]
    t=b.save(path,dict(species='Bicyclus anynana',scale=scale,yaw=yaw,soft=soft,seed=seed,offset=list(offset),left_eye_pigment=pigment[0],right_eye_pigment=pigment[1],nodule=nodule,lobes=lobes,central=central,lobe_ratio=round(float(ratio),3),air_tubes=len(tufts)))
    # same bonds in a mixed order: the solver no longer waits on the bond before, and runs about twice as fast
    d=json.load(open(path)); o=np.random.default_rng([seed,99]).permutation(len(d['bi']))
    for k in ('bi','bj','bm'): d[k]=np.array(d[k])[o].tolist()
    json.dump(d,open(path,'w'),separators=(',',':')); return t
if __name__=='__main__': import sys; t=build(sys.argv[1]); print({k:v for k,v in t.items() if k not in('feats',)})
