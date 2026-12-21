"""Cleared abdomen of a female phycitine moth, KOH-macerated, cut open at the front (+x), lying ventral side up, ovipositor to -x.
Proportions follow MacGown's film and its closing plate: round corpus bursae on a slender ductus with one bar-shaped signum in Cactoblastis cactorum;
elongate corpus on a short broad ductus, signum absent or a speck, in Melitara prodenialis."""
import numpy as np
from kit import *
CUTX,TAIL7=1770.,-1500.
SEGX=np.linspace(1950,TAIL7,7)                       # segments 2..7, front to back
KEY={('bar','slender','round'):'cactoblastis_cactorum',('none','broad','elongate'):'melitara_prodenialis',('speck','broad','elongate'):'melitara_prodenialis',
     ('pair','slender','round'):'undescribed_near_cactoblastis',('none','slender','elongate'):'undescribed_near_melitara',('speck','slender','elongate'):'undescribed_near_melitara'}
def species_of(signum,ductus,corpus): return KEY.get((signum,ductus,corpus),'no_match')
def half(x):
    """half width of the abdomen at x, flaring slightly at the hind margin of every segment"""
    a=np.interp(x,[-1565,-1500,-1250,-800,-200,600,1400,1960],[268,272,385,590,720,765,735,660]); q=np.clip((1950-x)/575,0,5.999)%1; return a*(1+.03*(q-.5))
def build(path,seed=1,scale=1.0,yaw=0.0,soft=1.0,signum='bar',ductus='slender',corpus='round',ductus_um=1400.,spermatophores=1,offset=(0.,0.),threads=230):
    b=Body(36*scale,seed); h=b.h; S=scale; g=b.rng; hw=46*S; FL=.43
    # materials: k, break strain, mN per unit strain per bond
    b.mat('cut',.95,.95,.90); b.mat('segm',.85,.80,.40); b.mat('m78v',.22,.20*soft,.12); b.mat('m78',.30,.36*soft,.15); b.mat('pleu',.24,.24*soft,.10); b.mat('duct',*((.90,.64*soft,.14) if ductus=='slender' else (.72,.37*soft,.10))); b.mat('ost',.95,3.0,.30); b.mat('sac',.80,.80*soft,.10)
    b.mat('gel',.10,1.2,.004); b.mat('gut',.88,1.9*soft,.05); b.mat('floc',.40,.90,.012); b.mat('teth',.09,.50,.010); b.mat('cling',.08,.40,.010); b.mat('mesent',.12,.16,.016); b.mat('scler',.95,2.5,1.6); b.mat('strand',.24,.075,.012); b.mat('chit',.9,.6,1.2); b.mat('sperm',.8,.7,.10); 
    b.organ('sternites',(.80,.60,.36),9,.65,10,clear=.95,gloss=.6,noise=.45); b.organ('tergites',(.80,.59,.35),9,.65,10,clear=.92,gloss=.6,noise=.45); b.organ('pleura',(.86,.70,.48),1.2,.5,8,clear=.28,gloss=.7)
    b.organ('segment_8',(.58,.34,.16),9,.65,10,gloss=.5,noise=.4,hair=60,hairy=.2,hair_color=(.45,.28,.14)); b.organ('ovipositor',(.70,.47,.25),8,.65,10,gloss=.4,noise=.4,hair=120,hairy=.7,hair_color=(.50,.33,.17)); b.organ('apophyses',(.42,.20,.08),9,.7,12,gloss=.5)
    b.organ('ductus_bursae',(.765,.565,.355),.6,.42,4.6,clear=.34,gloss=.8); b.organ('corpus_bursae',(.76,.555,.345),.5,.40,4.2,clear=.30,gloss=.8); b.organ('signum',(.34,.11,.045),8,.7,9,gloss=.6); b.organ('ostium',(.36,.14,.06),8,.7,9,gloss=.6); b.organ('spermatophore',(.60,.36,.17),1.0,.5,6,clear=.60,gloss=.5,noise=.3); b.organ('bursal_fluid',(.95,.93,.88),.3,.8,20,clear=.012)
    b.organ('gut',(.36,.21,.10),1.3,.5,6,gloss=.5,noise=.6); b.organ('residue',(.60,.40,.22),.3,.5,6,clear=.95,gloss=.4,noise=.5)
    # ---- body wall: single skin of plates, sampled on the flattened tube
    edge=np.cumsum(g.normal(0,1,40)); edge=(edge-np.linspace(edge[0],edge[-1],40)); edge=edge/np.abs(edge).max()*55
    N=90000; x=g.uniform(TAIL7-62,2010,N); ph=g.uniform(0,2*np.pi,N); a=half(x); bb=a*FL; ds=np.hypot(a*np.sin(ph),bb*np.cos(ph)); ok=g.random(N)<ds/a.max(); x,ph,a,bb=x[ok],ph[ok],a[ok],bb[ok]
    front=np.where(np.sin(ph)>-.19,CUTX,1950)+np.interp(np.mod(ph,2*np.pi),np.linspace(0,2*np.pi,40),edge); ok=x<front; x,ph,a,bb=x[ok],ph[ok],a[ok],bb[ok]
    W=b.thin(np.c_[x,a*np.cos(ph),bb*np.sin(ph)+bb+14]*S,.90*hw)
    m=(np.abs(np.sin(ph))>.35)&(x>np.where(ph<np.pi,1400,1560)); W2=np.c_[x,(a-38)*np.cos(ph),(bb-38)*np.sin(ph)+bb+14][m]*S; W3=np.c_[x,(a-76)*np.cos(ph),(bb-76)*np.sin(ph)+bb+14][m&(x>1500)]*S; W=np.r_[W,b.thin(W2,.90*hw),b.thin(W3,.90*hw)]      # antecostal thickening along the cut front margin, the part forceps can hold
    a=half(W[:,0]/S); s=(W[:,2]/S-14-a*FL)/(a*FL); sg=np.clip(np.floor((1950-W[:,0]/S)/575),0,5).astype(int); kind=np.where(np.abs(s)<.20,2,np.where(s>0,0,1)); q=np.clip((1950-W[:,0]/S)/575,0,5.999)%1; tint=1.04-.24*(q>.86)+.10*np.cos(q*6)*.5
    plates=[b.put(n,W[kind==k],r=.72*hw,tint=tint[kind==k],jit=.02) for k,n in enumerate(('sternites','tergites','pleura'))]; st,te,pl=plates; seg=np.r_[sg[kind==0],sg[kind==1],sg[kind==2]]; wall=np.r_[st,te,pl]
    # ---- segment 8, papillae anales, apophyses
    z8=150.
    r8=lambda P: np.sqrt((P[:,1]/S/np.interp(P[:,0]/S,[-1890,-1530],[160,205]))**2+((P[:,2]/S-z8)/np.interp(P[:,0]/S,[-1890,-1530],[100,104]))**2); e8=lambda P: (r8(P)-1)*140*S
    s8=b.shell('segment_8',lambda P: np.maximum(e8(P),np.maximum(-1880*S-P[:,0],P[:,0]+1535*S)),(-1900*S,-320*S,0),(-1520*S,320*S,360*S),r=.68*h); X=b.pts(); P8=X[s8]; rim=(P8[:,0]>-1560*S)|(P8[:,0]<-1850*S); inner=r8(P8)<.80; drop=s8[rim&inner]
    ovi=np.concatenate([b.fill('ovipositor',lambda P,sy=sy: ell(P,(-2030*S,sy*58*S,z8*S),(215*S,66*S,78*S)),(-2260*S,(sy*62-80)*S,60*S),(-1800*S,(sy*62+80)*S,290*S)) for sy in(-1,1)])
    ap=[]
    for sy in(-1,1):
        ap.append(b.tube('apophyses',np.array([(-1900,sy*70,z8-10),(-1600,sy*88,z8-20),(-1290,sy*(118+g.uniform(-12,12)),z8+5)])*S,12*S,h=26*S,r=12*S)[0])
        ap.append(b.tube('apophyses',np.array([(-1600,sy*185,z8+15),(-1380,sy*222,z8+40),(-1120,sy*(285+g.uniform(-18,18)),z8+70)])*S,12*S,h=26*S,r=12*S)[0])
    # ---- ductus and corpus bursae: ductus path of exactly `ductus_um` (at scale 1) from the ostium to the neck of the sac
    rd=52. if ductus=='slender' else 118.; A=np.array([340.,340.,140.]) if corpus=='round' else np.array([480.,255.,130.]); A=A*g.uniform(.95,1.05); zg=np.array(max(A[2],rd)+70.)
    x0=-1500.; z0=z8; span=min(ductus_um*(g.uniform(.80,.90) if ductus=='slender' else g.uniform(.94,.97)),1700.); w=g.choice([-1,1]); u=np.linspace(0,1,160); sh=np.sin(np.pi*u*(2 if ductus=='slender' else 1))*np.sin(np.pi*u)**.6*w
    mk=lambda m: np.c_[x0+span*u,m*sh,z0+(zg-z0)*np.clip(u*span/330,0,1)**.8]; L=lambda p: np.linalg.norm(np.diff(p,axis=0),axis=1).sum(); lo,hi=0.,900.
    for _ in range(40): m=(lo+hi)/2; lo,hi=(m,hi) if L(mk(m))<ductus_um else (lo,m)
    D=mk((lo+hi)/2); dl=L(D); du,ta=b.tube('ductus_bursae',D*S,(rd if ductus=='slender' else np.interp(u*span,[0,150],[70,rd]))*S,solid=False); q=b.X[-1]; fz=np.interp(ta/ta.max(),[0,.12,1],[.75,.75,1] if ductus=='slender' else [.70,.5,.5]); q[:,2]=np.interp(ta/S,np.r_[0,np.cumsum(np.linalg.norm(np.diff(D,axis=0),axis=1))],D[:,2])*S*(1-fz)+q[:,2]*fz
    nx=A[0]*np.sqrt(1-((rd+4)/A[1])**2); C=np.array([D[-1,0]+nx-4,0.,zg]); fc=lambda P: ell(P,C*S,A*S); cs=b.surface(fc,(C-A)*S,(C+A)*S,.5*h); cs=cs[cs[:,0]>(C[0]-nx)*S]; co=b.put('corpus_bursae',cs,jit=.02)
    th=np.linspace(0,2*np.pi,int(2*np.pi*76/17)+1)[:-1]; os_=b.put('ostium',np.r_[np.c_[np.full(len(th),x0),72*np.cos(th),z0+54*np.sin(th)],np.c_[np.full(len(th),x0-18),74*np.cos(th),z0+56*np.sin(th)]]*S,r=11.5*S,jit=.02)
    # signum: dark sclerotised thickening lying on the ventral wall of the sac
    top=lambda x,y: C[2]+A[2]*np.sqrt(np.maximum(0,1-((x-C[0])/A[0])**2-((y-C[1])/A[1])**2)); sgp=[]
    def bar(cx,cy,ln,wd,ang):
        n=max(2,int(ln/15)); m=max(1,int(wd/15)); e=np.array([np.cos(ang),np.sin(ang)]); f=np.array([-e[1],e[0]]); out=[]
        for i in range(n):
            t=(i/(n-1)-.5); ww=m if abs(t)<.36 else max(1,m-1)
            for j in range(ww): p=np.array([cx,cy])+e*t*ln+f*((j-(ww-1)/2)*15+10*t*t*4); out.append((p[0],p[1],top(*p)-4))
        return out
    ang=np.pi/2+g.uniform(-.25,.25)
    if signum=='bar': sgp=bar(C[0]+g.uniform(-.25,.05)*A[0],g.uniform(-30,30),g.uniform(255,330)*(1 if corpus=='round' else .85),44,ang)
    elif signum=='pair': sgp=[q for s_ in(-1,1) for q in bar(C[0]+g.uniform(-.1,.1)*A[0]+s_*(0 if corpus=='round' else 150),s_*(.50*A[1] if corpus=='round' else .28*A[1]),g.uniform(150,185),44,g.uniform(-.3,.3)+(0 if corpus=='round' else np.pi/2))]
    elif signum=='speck': cx,cy_=C[0]+g.uniform(-.3,.3)*A[0],g.uniform(-.3,.3)*A[1]; sgp=[(cx+dx,cy_+dy,top(cx+dx,cy_+dy)-4) for dx,dy in((0,0),(14,3),(-13,4),(3,14),(-2,-14))]
    si=b.put('signum',np.array(sgp)*S,r=11.5*S,feat='signum',jit=.02) if len(sgp) else np.array([],int)
    # spermatophores: oval bladders with a curved neck, side by side in the sac
    sp=[]; t0=g.uniform(0,2*np.pi); R=[0,0,.46,.50][spermatophores]
    for k in range(spermatophores):
        th=(t0+2*np.pi*k/max(1,spermatophores)) if corpus=='round' else 0; c=C+(np.array([R*A[0]*np.cos(th),R*A[1]*np.sin(th),0]) if corpus=='round' else np.array([(k-(spermatophores-1)/2)*(300 if spermatophores<3 else 250)+g.uniform(-12,12),g.uniform(-60,60),0])); rr=np.array([94,94,66.])*g.uniform(.92,1.06)
        q=b.fill('spermatophore',lambda P: ell(P,c*S,rr*S),(c-rr)*S,(c+rr)*S,h=28*S,r=.56*28*S,feat=f'spermatophore_{k+1}'); d=C-c; d=d/(np.linalg.norm(d)+1e-6) if np.linalg.norm(d)>30 else np.array([np.cos(t0),np.sin(t0),0]); e=np.array([-d[1],d[0],0]); nk,_=b.tube('spermatophore',np.array([c+d*80,c+d*105+e*30,c+d*110+e*70])*S,11*S,h=22*S,r=11*S,feat=f'spermatophore_{k+1}'); sp.append((q,nk))
    X=b.pts(); occ=cKDTree(np.concatenate([X[du],X[co]]+[X[np.r_[q]] for q in sp])); G=b.grid((C-A)*S,(C+A)*S,62*S); G=G[fc(G)<-1.0*h]; G=G[occ.query(G)[0]>1.15*h] if len(G) else G; fl=b.put('bursal_fluid',G,r=24*S)
    # ---- gut remains: a flat collapsed ribbon lying over the genitalia, from the rectum to near the cut end
    yk=g.uniform(-1,1,7)*np.array([.1,.5,.8,1,1,1,1])*95; xk=np.array([-1200,-900,-600,-300,300,900,1500.]); gy=lambda x: np.interp(x,xk,yk); gw=lambda x: np.interp(x,[-1200,-1050,-700,-300,300,800,1150,1520],[60,130,220,290,330,300,220,130])
    topz=lambda x: np.interp(x,[-1200,-1050,-850,-600,1250,1520],[315,348,390,415,415,380]); gt=lambda x: np.interp(x,[-1200,-600,1500],[30,44,44])      # the same for every specimen: nothing outside may betray what lies below
    def fg(P): xx=P[:,0]/S; return (np.sqrt(((P[:,1]/S-gy(xx))/gw(xx))**2+((P[:,2]/S-topz(xx)-.10*np.abs(P[:,1]/S-gy(xx))*-1)/gt(xx))**2)-1)*gt(xx)*S
    gu=b.fill('gut',lambda P: np.maximum(fg(P),np.maximum(-1200*S-P[:,0],P[:,0]-1500*S)),(-1230*S,-460*S,150*S),(1510*S,460*S,620*S),skin=False,r=.70*h)
    X=b.pts(); keep=cKDTree(X[np.r_[du,co,s8,os_,*ap]]).query(X[gu])[0]>.85*h; bad=gu[~keep]
    # ---- macerated tissue: shreds of muscle, trachea and fat as loose threads filling the rest of the cavity
    # their pattern seen from above does not depend on the organs: each thread is drawn flat, then slid to a free depth
    X=b.pts(); live=np.ones(b.n,bool); live[bad]=False; live[drop]=False; occ=cKDTree(X[live]); hr=34*S; taken=np.zeros((0,3)); strands=[]
    for n_ in range(int(threads)+int(g.integers(4,17))):
        x=g.uniform(-1440,1680); q=np.array([x,g.uniform(-.86,.86)*half(x)]); d=g.uniform(0,2*np.pi); pts=[]
        if n_>=threads: q=np.array([g.uniform(-1450,-1200),g.uniform(-110,110)]); d=g.normal(0,.35)      # a varying bundle over the hind end of the duct
        for k in range(int(g.integers(10,26))): pts.append(q.copy()); d+=g.normal(0,.28); q=q+34*np.array([np.cos(d),np.sin(d)])
        p2=np.array(pts); a=half(p2[:,0]); ok=(p2[:,0]>-1450)&(p2[:,0]<1690)&(np.abs(p2[:,1])<.88*a); run=max((list(r_) for r_ in np.split(np.arange(len(p2)),np.nonzero(~ok)[0])),key=len); run=[i for i in run if ok[i]]
        if len(run)<5: continue
        p2=p2[run]; a=half(p2[:,0]); c_=np.sqrt(1-(p2[:,1]/a)**2)*a*FL; lo_,hi_=14+a*FL-c_+38,14+a*FL+c_-40; wob=.10*np.sin(np.arange(len(p2))*g.uniform(.2,.5)+g.uniform(0,6)); best=None
        for f in np.r_[g.uniform(0,1,7),.93,.80,.06]:
            P=np.c_[p2,lo_+(hi_-lo_)*np.clip(f+wob,0,1)]; hit=occ.query(P*S)[0]<.86*h
            if len(taken): hit|=cKDTree(taken).query(P)[0]<29
            if best is None or hit.sum()<best[0]: best=(hit.sum(),P,hit)
            if not hit.any(): break
        n_,P,hit=best; P=P[~hit] if hit.any() else P
        if len(P)<4: continue
        taken=np.r_[taken,P]; strands.append(b.put('residue',P*S,r=hr*g.uniform(.50,.85),tint=g.uniform(.6,1.15),jit=.03))
    re=np.concatenate(strands)
    # ---- bonds
    X=b.pts(); dead=np.r_[bad,drop]; gu=gu[keep]; s8=s8[~np.isin(s8,drop)]
    t=cKDTree(X[wall]); p=t.query_pairs(1.66*hw,output_type='ndarray'); k=np.r_[np.zeros(len(st)),np.ones(len(te)),np.full(len(pl),2)]; ka,kb=k[p[:,0]],k[p[:,1]]; same=(ka==kb)&(ka<2); sm=seg[p[:,0]]==seg[p[:,1]]; link=(ka==2)|(kb==2)
    for m,n in((same&sm,'cut'),(same&~sm,'segm'),(link,'pleu')): b.B.append(np.c_[wall[p[m,0]],wall[p[m,1]],np.full(m.sum(),b.midx[n])])
    b.mesh(s8,'scler',X=X); b.mesh(ovi,'scler',X=X); T=lambda *a,**k: b.tie(*a,X=X,**k)
    T(ovi[X[ovi][:,0]>-2010*S],s8,'scler',reach=4.2,k=6)
    for i,q in enumerate(ap): b.mesh(q,'chit',reach=1.6,X=X); T(q[:5],(ovi if i%2==0 else s8),'cut',reach=2.6,k=3)
    for q,n,c in((st,'m78v',1),(te,'m78',2)): e=q[X[q][:,0]<-1480*S]; T(s8[X[s8][:,0]>-1600*S],e,n,reach=3.4,k=c,p=.65 if c==1 else 1.)
    T(pl[X[pl][:,0]<-1480*S],s8,'m78v',reach=3.0,k=1,p=.6)
    b.mesh(du,'duct',X=X,reach=1.75); b.mesh(co,'sac',X=X,reach=1.75); T(du[ta>ta.max()-1.6*h],co,'duct',reach=2.1,k=5); T(du[ta<2.6*h],s8,'ost',reach=3.2,k=5); b.mesh(os_,'chit',reach=.95,X=X); T(os_,du[ta<2.0*h],'ost',reach=1.5,k=4); T(os_,s8,'ost',reach=4.5,k=3)
    if len(si): b.mesh(si,'chit',reach=.75,X=X); T(si,co,'chit',reach=1.4,k=4)
    for q,nk in sp: b.mesh(q,'sperm',reach=1.3,X=X); b.mesh(nk,'sperm',reach=1.2,X=X); T(nk,q,'sperm',reach=1.3,k=3); T(q,co,'gel',reach=2.6,k=1,p=.5)
    if len(fl): b.mesh(fl,'gel',reach=2.9,X=X); T(fl,co,'gel',reach=2.3,k=3)
    b.mesh(gu,'gut',X=X)
    for q in strands:
        for k in(1,2): l_=np.linalg.norm(X[q[:-k]]-X[q[k:]],axis=1)<k*40*S; b.B.append(np.c_[q[:-k],q[k:],np.full(len(q)-k,b.midx['floc'])][l_])
    b.mesh(re,'teth',reach=1.25,X=X); hi_=re[X[re][:,2]>300*S]
    T(hi_,st,'teth',reach=2.2,k=2,p=.5); T(re,te,'teth',reach=2.2,k=2,p=.5); T(re,gu,'teth',reach=1.9,k=1,p=.10); T(re,du,'teth',reach=1.9,k=1,p=.07); T(re,co,'teth',reach=1.9,k=1,p=.05); T(gu,co,'cling',reach=2.6,k=2,p=.33); T(gu,du,'cling',reach=2.6,k=2,p=.26); T(gu,st,'mesent',reach=6.8,k=1,p=.12); T(re,st,'mesent',reach=3.5,k=1,p=.12); T(co,te,'teth',reach=3.6,k=1,p=.38); T(du,te,'teth',reach=3.6,k=1,p=.16);
    # suspensory strands: run obliquely forward from the genitalia to the sternites. Peeling the sternites from the front lets go of them one by one; a pull from the tail loads all of them at once
    tst=cKDTree(X[st][:,:2])
    for a,p_ in((co[X[co][:,2]>C[2]*S],.40),(du[X[du][:,2]>np.median(X[du][:,2])],.25),(gu,.05)):
        a=a[g.random(len(a))<p_]; d,j=tst.query(X[a][:,:2]+np.c_[g.uniform(300,520,len(a)),g.uniform(-60,60,len(a))]*S); m=d<1.5*hw; b.B.append(np.c_[a[m],st[j[m]],np.full(m.sum(),b.midx['strand'])])
    b=prune(b,dead); b.tiecount={k:int((b.B[0][:,2]==v).sum()) for k,v in b.midx.items()}
    c,s_=np.cos(np.radians(yaw)),np.sin(np.radians(yaw))
    for q in range(len(b.X)): x=b.X[q]; b.X[q]=np.c_[c*x[:,0]-s_*x[:,1]+offset[0],s_*x[:,0]+c*x[:,1]+offset[1],x[:,2]]
    return b.save(path,dict(species=species_of(signum,ductus,corpus),signum=signum,ductus=ductus,corpus=corpus,ductus_um=round(dl*S,1),spermatophores=int(spermatophores),sex='female',scale=scale,yaw=yaw,soft=soft,seed=seed,offset=[float(q) for q in offset]))
def prune(b,dead):
    """drop particles that ended up inside another organ; keeps numbering and bonds consistent"""
    live=np.ones(b.n,bool); live[dead]=False; new=np.cumsum(live)-1; X,O,R,T,F=(np.concatenate(q)[live] for q in(b.X,b.O,b.R,b.T,b.F)); B=np.concatenate(b.B).astype(int); B=B[live[B[:,0]]&live[B[:,1]]]
    b.X,b.O,b.R,b.T,b.F=[X],[O],[R],[T],[F]; b.B=[np.c_[new[B[:,0]],new[B[:,1]],B[:,2]]]; b.n=int(live.sum()); return b
def draw(seed):
    """random specimen; about one in five fits none of the descriptions"""
    g=np.random.default_rng(seed); fit=[k for k in KEY]; rest=[(s,d,c) for s in('bar','pair','speck','none') for d in('slender','broad') for c in('round','elongate') if (s,d,c) not in KEY]
    sp=['cactoblastis_cactorum','melitara_prodenialis','undescribed_near_cactoblastis','undescribed_near_melitara','no_match'][g.integers(5)]; pool=rest if sp=='no_match' else [k for k in fit if KEY[k]==sp]; s,d,c=pool[g.integers(len(pool))]
    return dict(signum=s,ductus=d,corpus=c,ductus_um=float(round(g.uniform(1050,1900) if d=='slender' else g.uniform(480,900),0)),spermatophores=int(g.integers(4)),scale=float(round(g.uniform(.92,1.08),3)),yaw=float(round(g.uniform(-18,18),1)),soft=float(round(g.uniform(.88,1.12),3)),offset=(float(round(g.uniform(-350,350))),float(round(g.uniform(-350,350)))))
if __name__=='__main__': import sys; t=build(sys.argv[1]); print({k:v for k,v in t.items() if k not in('feats','organs')})
