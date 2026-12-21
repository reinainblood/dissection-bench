"""Head of a red harvester ant (Pogonomyrmex), cut off and lying face up in buffer, mandibles toward -x.

Brain surface, brain shading, where the jaw muscle lies and how close the cuticle comes: Pogonomyrmex pima, micro-CT with the brain outlined by people
(Toulkeridou et al. 2023, Zenodo 8404257, CC0), resampled to ant_scan.npz by work/ant/derive.py. P. pima is a small ant, the film's P. barbatus a big one:
everything taken from the scan is enlarged by SCAN_TO_HEAD, which makes the head HEAD_WIDTH um wide. The rest of the head is modelled."""
import os, numpy as np
from scipy.ndimage import map_coordinates
from kit import *
HEAD_WIDTH=2080.0; SCAN_TO_HEAD=1.92
CENTRE=np.array([-60.0,0.0,-95.0])   # middle of the head capsule in scan axes (um of the small ant): back, side, up
AX,AY,AZ=1000.0,HEAD_WIDTH/2,790.0   # half length, half width, half depth of the capsule, um of the big ant
E1,E2=3.1,2.3
SIDES=(('left',-1),('right',1))      # the ant's own left and right: it faces -x with its face up, so its left is -y
def _scan():
    d=np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)),'ant_scan.npz')); s=d['sdf'].astype(np.float32); v=d['valid']; i=d['inten'].astype(np.float32); m=lambda a:a[:,::-1]
    both=v&m(v); S=np.where(both,.5*(s+m(s)),np.where(v,s,np.where(m(v),m(s),125))); I=np.where(v,i,np.where(m(v),m(i),np.nan)); return S,I,np.array([d['ap0'],d['la0'],d['dv0']],float),float(d['step'])
def capsule_field(S):
    a=np.array([AX,AY,AZ])*S
    def f(P):
        q=np.abs(P/a); x=q[:,0]; front=P[:,0]<0
        s=((x**E1+q[:,1]**E1)**(E2/E1)+q[:,2]**E2)**(1/E2); R=np.linalg.norm(P,axis=1); d=R*(1-1/np.maximum(s,1e-3)); e=-(P[:,2]+.80*a[2]); w=110*S; h=np.maximum(w-np.abs(d-e),0)/w; return np.maximum(d,e)+h*h*w*.25 # flat underside, rounded edge
    return f
def ridges(b,f,a,depth,across,along):
    """points in lengthwise rows on the level set f=-depth: the parallel ridges on a harvester ant's head"""
    n=int(2*np.pi*a[1]*.95/across); th=np.linspace(0,2*np.pi,2000); C=np.c_[np.zeros(2000),a[1]*np.cos(th),a[2]*np.sin(th)]; s=f(C); C*=(1-(s+depth)/np.linalg.norm(C,axis=1))[:,None]; L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))]; ph=np.interp(np.arange(n)/n*L[-1],L,th); T=[]
    for q in ph:
        u=np.linspace(-1,1,600)*np.pi/2; P=np.c_[a[0]*np.sin(u)*1.0,a[1]*np.cos(u)*np.cos(q),a[2]*np.cos(u)*np.sin(q)]
        for _ in range(4): P=P*(1-(f(P)+depth)/np.maximum(np.linalg.norm(P,axis=1),1))[:,None]
        l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; t=np.arange(b.rng.uniform(0,along),l[-1],along); T.append(np.c_[[np.interp(t,l,P[:,k]) for k in range(3)]].T)
    order=sorted(range(n),key=lambda k:int(f'{k%64:06b}'[::-1],2)); K=[]
    for k in order:
        p=T[k]
        if K: p=p[cKDTree(np.concatenate(K)).query(p)[0]>.80*across]
        K.append(p)
    return np.concatenate(K)
def draw(seed):
    g=np.random.default_rng(seed); return dict(scale=float(round(g.uniform(.92,1.08),3)),yaw=float(round(g.uniform(-18,18),1)),soft=float(round(g.uniform(.88,1.12),3)),calyx=float(round(g.uniform(.86,1.22),3)),cyst=str(g.choice(['none','left','right'])),lobes=str(g.choice(['equal','left_smaller','right_smaller'])),antenna=str(g.choice(['left','right'])),offset=(float(round(g.uniform(-350,350))),float(round(g.uniform(-350,350)))))
def build(path,seed=1,scale=1.0,yaw=0.0,soft=1.0,calyx=1.0,cyst='none',lobes='equal',antenna='right',offset=(0.0,0.0)):
    S=scale; b=Body(42*S,seed); g=b.rng; K=SCAN_TO_HEAD*S; hb=42*S; hc=62*S; hm=82*S; hs=54*S; R=lambda h:h/b.h
    # materials: stiffness, strain at break, mN per unit strain per bond
    b.mat('cut',.95,1.3,1.6); b.mat('crack',.40,.05,1.8); b.mat('brain',.55,.62*soft,.20); b.mat('lobe',.55,.60*soft,.20); b.mat('nerve',.55,.12,.04); b.mat('fibre',.70,1.2,.06); b.mat('bundle',.60,1.1,.04); b.mat('fascia',.08,.18,.010); b.mat('tendon',.25,.24,.03); b.mat('stalk',.20,.35,.02); b.mat('origin',.14,.24,.014); b.mat('insert',.45,.60,.03); b.mat('teth',.12,.27,.012); b.mat('mouth',.60,.60,.25); b.mat('root',.45,.60,.10); b.mat('gland',.25,.5,.03); b.mat('limb',.75,.40,1.0); b.mat('embed',.6,.9,.10)
    b.organ('capsule',(.50,.175,.075),9,.65,10,gloss=.95,noise=.22,hair=95,hairy=.16,hair_color=(.80,.62,.36)); b.organ('eyes',(.075,.050,.045),9,.65,10,gloss=1.0,noise=.10); b.organ('mandibles',(.34,.105,.05),10,.70,12,gloss=.95,noise=.25,hair=80,hairy=.10,hair_color=(.80,.62,.36)); b.organ('antenna',(.50,.18,.08),9,.70,12,gloss=.8,hair=34,hairy=.5,hair_color=(.78,.60,.36))
    b.organ('mouthparts',(.80,.68,.50),.9,.45,5.5,gloss=.6,noise=.35); b.organ('jaw_muscle',(.84,.71,.60),.7,.60,6.0,gloss=.55,noise=.22); b.organ('glands',(.88,.85,.70),.35,.45,5.0,clear=.30,gloss=.7); b.organ('air_sacs',(.86,.90,.92),.3,.5,6,clear=.16,gloss=.9)
    b.organ('brain',(.95,.94,.90),.50,.40,4.6,gloss=.55,noise=.10); b.organ('optic_lobe_left',(.87,.84,.74),.50,.40,4.6,gloss=.55,noise=.12); b.organ('optic_lobe_right',(.87,.84,.74),.50,.40,4.6,gloss=.55,noise=.12); b.organ('optic_nerve',(.90,.88,.80),.5,.45,5); b.organ('oesophagus',(.84,.78,.62),.6,.45,5); b.organ('cyst',(.16,.085,.04),1.2,.6,7,gloss=.7,noise=.5)
    F,I,o0,st=_scan(); wob=g.normal(0,1,(3,3)); ph=g.uniform(0,6.28,(3,3))
    def scan(P): # head um -> scan um, with a little individual variation of shape
        q=P/K+CENTRE; d=np.zeros_like(q)
        for a in range(3):
            for c in range(3): d[:,a]+=3.2*wob[a,c]*np.sin(q[:,c]/95+ph[a,c])
        return q+d
    samp=lambda A,q,cv: map_coordinates(A,((q-o0)/st).T,order=1,cval=cv,mode='constant')
    def cw(q): return np.clip((q[:,2]-20+.9*(q[:,0]-90))/110,0,1) # 0 in the stalk of the brain, 1 in the calyces (top and back)
    def warp(q): q=q.copy(); q[:,1]/=1+(calyx-1)*cw(q); return q
    f_all=lambda P: samp(F,warp(scan(P)),125.)*K
    small={'left':lobes=='left_smaller','right':lobes=='right_smaller'}
    KN=np.array([-38.,0.,-108.]) # where the optic lobe leaves the brain (scan axes), side coordinate ~190
    def lobe(P,sg,sm):
        q=scan(P); y=q[:,1]*sg; r0,r1,L=(36,27,264) if sm else (56,36,342); c=cap(np.c_[q[:,0],y,q[:,2]],(KN[0],188,KN[2]+6),(KN[0]+14,L-r1,KN[2]-16),r0,r1); return c*K
    def f_brain(P): q=scan(P); return np.maximum(f_all(P),np.where((q[:,0]<30)&(q[:,2]<-30),(np.abs(q[:,1])-192)*K,-999))
    L3=np.array([330,330,330])*K; box=lambda lo,hi:((np.array(lo,float)-CENTRE)*K,(np.array(hi,float)-CENTRE)*K)
    lo,hi=box((-330,-300,-380),(340,300,260)); fcap=capsule_field(S); brain=b.fill('brain',lambda P:np.maximum(f_brain(P),fcap(P)+2.0*hc),lo,hi,h=hb); X=b.pts(); q=warp(scan(X[brain])); sh=samp(np.nan_to_num(I,nan=150.),scan(X[brain]),150.)
    inC=(cw(q)>.5)&(np.abs(q[:,1])>6); t=np.where(inC,1.05,.95)*np.clip(1+(sh-150)/150*.35,.80,1.12)*np.where((np.abs(cw(q)-.45)<.10),.86,1.0)*np.where(np.abs(q[:,1])<9,.86,1.0); b.T[-1][:]=np.clip(t*128,1,255); b.F[-1][:]=np.where(inC&(q[:,1]<0),b.feat('calyx_left'),np.where(inC,b.feat('calyx_right'),0))
    OL={}
    for nm,sg in SIDES: lo,hi=box((-130,sg*265-120,-200),(60,sg*265+120,-20)); OL[nm]=b.fill('optic_lobe_'+nm,lambda P,sg=sg,nm=nm: np.maximum(lobe(P,sg,small[nm]),-f_brain(P)+.45*hb),lo,hi,h=hb,skin=True)
    X=b.pts(); soft_ids=np.concatenate([brain,*OL.values()])
    cy=np.array([],int)
    if cyst!='none':
        sg=dict(SIDES)[cyst]; B=X[brain]; qq=scan(B); k=np.argmin(np.linalg.norm(qq-np.array([28,sg*212*max(1,calyx),66]),axis=1)+40*(np.abs(f_brain(B))>hb)); c=B[k]+np.array([-10*S,sg*42*S,24*S]); cy=b.fill('cyst',lambda P: ell(P,c,(88*S,76*S,76*S)),c-100*S,c+100*S,h=30*S,r=17*S)
        dead=cKDTree(b.pts()[cy]).query(X[brain])[0]<26*S
    # capsule
    fc=capsule_field(S); sock=[np.array([-560.,sg*330.,0])*S for _,sg in SIDES]; hole=np.array([AX*.97,0,-170])*S
    def open_(P): # neck opening and the two antenna sockets
        d=np.sqrt((P[:,1]/1.15)**2+((P[:,2]-hole[2]))**2); a=(P[:,0]>.55*AX*S)&(d<250*S)
        for s_ in sock: a|=(P[:,2]>0)&(np.hypot(P[:,0]-s_[0],P[:,1]-s_[1])<105*S)
        return a
    lo,hi=-np.array([AX,AY,AZ])*S-60*S,np.array([AX,AY,AZ])*S+60*S; inner=b.surface(fc,lo,hi,1.40*hc,1.16*hc); outer=ridges(b,fc,np.array([AX,AY,AZ])*S,.5*hc,64*S,53*S); A=np.r_[outer,inner]; A=A[~open_(A)]; lay=np.arange(len(A))
    eyeq=np.zeros(len(A),bool); EC=[np.array([-120.,sg*930.,215.])*S for _,sg in SIDES]
    for c in EC: eyeq|=((A[:,0]-c[0])/(205*S))**2+((A[:,2]-c[2])/(160*S))**2+((A[:,1]-c[1])/(230*S))**2<1
    face=A[:,0]<-.80*AX*S; pc=A[~eyeq&~face]; caps=b.put('capsule',pc,r=.57*hc,jit=.02,tint=.95+.06*np.sin(pc[:,0]/(90*S)+2*np.sin(pc[:,1]/(130*S)))); pe=A[eyeq]; eyes=b.put('eyes',pe+pe*np.array([0,.028,.02]),r=.58*hc,jit=.02)
    # mandibles, closed, with the clypeus that carries them
    def fm(P):
        P=P/S; y=np.abs(P[:,1]); x=P[:,0]; hw=np.interp(x,[-1600,-1560,-1430,-1230,-930,-800],[0,110,330,560,690,690]); th=np.interp(x,[-1600,-1400,-1000,-800],[55,95,165,185]); zc=np.interp(x,[-1600,-900],[-235,-130]); q=np.sqrt((y/np.maximum(hw,1))**4+((P[:,2]-zc)/th)**4)**.5; d=(q-1)*np.minimum(hw,th); return np.maximum(d,18-fc(P*S)/S)*S
    cly=b.put('mandibles',A[face&~eyeq],r=.57*hc,jit=.02,tint=1.25); man=b.fill('mandibles',fm,np.array([-1660,-760,-420])*S,np.array([-760,760,180])*S,h=62*S,r=.58*62*S); X=b.pts(); q=X[man]; b.T[-1][(np.abs(q[:,1])<70*S)&(q[:,0]<-1090*S)]=52; man=np.r_[cly,man]
    # what fills the head in front: pharynx, food pocket, labium
    fin=lambda P: fc(P)+2.05*hc
    gap=lambda P: np.minimum(f_all(P),np.minimum(lobe(P,-1,small['left']),lobe(P,1,small['right'])))
    fmo=lambda P: np.maximum(np.maximum(np.minimum(ell(P,np.array([-580,0,-230])*S,np.array([300,290,250])*S),cap(P,np.array([-900,0,-200])*S,np.array([-620,0,-220])*S,180*S,210*S)),fin(P)+.2*hs),-gap(P)+.9*hs)
    mou=b.fill('mouthparts',fmo,np.array([-1100,-340,-560])*S,np.array([-200,340,60])*S,h=62*S,r=.56*62*S); X=b.pts(); fd=np.linalg.norm(X[mou]-np.array([-570,0,-225])*S,axis=1)<150*S; b.T[-1][fd]=np.where(g.random(fd.sum())<.5,172,84)
    # gullet, through the hole in the brain to the neck
    oes,_=b.tube('oesophagus',[(x,0,z) for x,z in [((p[0]-CENTRE[0])*K,(p[1]-CENTRE[2])*K) for p in ((-345,-60),(-260,-52),(-170,-57),(-80,-74),(10,-102),(100,-120),(170,-145),(330,-205))]],16*S,h=hb,r=.5*hb); X=b.pts(); d=cKDTree(X[brain]).query(X[oes])[0]
    # jaw muscle: strands from the capsule wall toward the tendon of each mandible, only where the scan shows muscle
    muscle=[]; chain=[]; bun=[]; kept=[]; ap={sg:np.array([-700,sg*470,-160])*S for _,sg in SIDES}; W=b.surface(fc,lo,hi,2.65*hc,hm*1.02); W=W[(W[:,0]>-520*S)]
    def is_m(P):
        q=scan(P); v=samp(np.nan_to_num(I,nan=-1e3),q,-1e3); ok=np.where(v<0,True,v>96); return ok&(fin(P)<-.1*hm)&(gap(P)>.80*hm)&(fmo(P)>.7*hm)&~((np.abs(P[:,1])<150*S)&(P[:,0]<-250*S))
    occ=[]; tree=None; n_s=0; SP=.88*hm
    for w in W[g.permutation(len(W))]:
        sg=1 if w[1]>0 else -1; t=ap[sg]; L=np.linalg.norm(t-w); m=int(L/(hm*.72)); 
        if m<2: continue
        line=w+(t-w)*np.linspace(0,1,m+1)[:,None]; ok=is_m(line)
        if len(kept): ok&=cKDTree(np.concatenate(kept)).query(line)[0]>SP
        if ok.sum()<2: continue
        kept.append(line[ok]); chain.append(np.full(ok.sum(),n_s)); bun.append(w); n_s+=1
    Q=np.concatenate(kept); cid=np.concatenate(chain); bun=np.array(bun); mus=b.put('jaw_muscle',Q,r=.44*hm,jit=.05,tint=g.uniform(.86,1.10,n_s)[cid])
    # fascicles: neighbouring strands that stay together when pulled
    nb=12; cs=bun[g.choice(len(bun),nb,replace=False)]
    for _ in range(6): lab=cKDTree(cs).query(bun)[1]; cs=np.array([bun[lab==k].mean(0) if (lab==k).any() else cs[k] for k in range(nb)])
    fl=lab[cid]
    # glands: a loose tangle in front of and over the brain
    gl=[]; room=lambda P:(fin(P)<-12*S)&(gap(P)>34*S)&(fmo(P)>.5*hs)&(P[:,0]<40*S)
    for k in range(26):
        for _ in range(60):
            p0=g.uniform([-860,-620,-60],[-150,620,560])*S
            if room(p0[None])[0]: break
        else: continue
        p=[p0]; v=g.normal(0,1,3)
        for _ in range(9):
            for _ in range(12):
                v=.5*v+g.normal(0,1,3)*[1,1,.7]; v/=np.linalg.norm(v); c=p[-1]+v*62*S
                if room(c[None])[0]: p.append(c); break
            else: break
        if len(p)>3:
            p=np.array(p); p=p[cKDTree(b.pts()).query(p)[0]>36*S]
            if len(p)>3 and np.linalg.norm(np.diff(p,axis=0),axis=1).max()<190*S: a,_=b.tube('glands',p,14*S,h=48*S,r=25*S); gl.append(a)
    gl=np.concatenate(gl) if gl else np.array([],int); X=b.pts()
    G=b.grid((-300*S,-560*S,-420*S),(900*S,560*S,620*S),hm*1.05); d=cKDTree(X).query(G)[0]; G=G[(d>.78*hm)&(fin(G)<-.2*hm)&(gap(G)>.3*hm)&(gap(G)<2.2*hm)]; air=b.put('air_sacs',G,r=.45*hm)
    # antenna
    sg=dict(SIDES)[antenna]; s0=sock[0 if sg<0 else 1]; zt=AZ*S*.80; pa=[(s0[0]+30*S,s0[1],zt-40*S),(s0[0]-40*S,s0[1]+sg*90*S,zt+110*S),(s0[0]+260*S,s0[1]+sg*620*S,zt+60*S),(s0[0]+430*S,s0[1]+sg*1050*S,zt-300*S),(s0[0]+120*S,s0[1]+sg*1330*S,zt-700*S),(s0[0]-420*S,s0[1]+sg*1480*S,-AZ*S*.72)]; ant,al=b.tube('antenna',pa,[34*S,26*S,31*S,34*S,34*S,38*S],h=44*S,r=27*S)
    X=b.pts(); M=lambda a,m,h,reach=1.5: b.mesh(a,m,reach=reach*R(h),X=X); T=lambda a,c,m,reach,k=3,p=1.0: b.tie(a,c,m,X=X,reach=reach*S/b.h,k=k,p=p)
    M(brain,'brain',hb); [M(o,'lobe',hb) for o in OL.values()]
    if len(cy): M(cy,'cut',30*S); T(cy,brain,'embed',62,k=2,p=.6)
    # plates of cuticle: strong inside, weaker along the lines where it cracks
    C=X[caps]; sd=b.thin(C,980*S)
    for _ in range(8): lab=cKDTree(sd).query(C)[1]; sd=np.array([C[lab==k].mean(0) if (lab==k).any() else sd[k] for k in range(len(sd))])
    sd=sd+g.normal(0,70*S,sd.shape); pl=cKDTree(sd).query(C)[1]; t=cKDTree(C); pr=t.query_pairs(1.46*hc,output_type='ndarray'); same=pl[pr[:,0]]==pl[pr[:,1]]; b.B.append(np.c_[caps[pr[:,0]],caps[pr[:,1]],np.where(same,b.midx['cut'],b.midx['crack'])]); 
    M(eyes,'cut',hc); T(eyes,caps,'cut',90,k=4); M(man,'cut',63*S); T(man,caps,'crack',88,k=4); T(man[len(cly):],cly,'cut',100,k=4); M(mou,'mouth',62*S); T(mou,man,'root',120,k=3); T(mou,caps,'teth',120,k=1,p=.15)
    same=np.nonzero(cid[1:]==cid[:-1])[0]; dd=np.linalg.norm(Q[same+1]-Q[same],axis=1); same=same[dd<1.9*hm]; b.B.append(np.c_[mus[same],mus[same+1],np.full(len(same),b.midx['fibre'])])
    pr=cKDTree(X[mus]).query_pairs(1.42*hm,output_type='ndarray'); pr=pr[cid[pr[:,0]]!=cid[pr[:,1]]]; b.B.append(np.c_[mus[pr[:,0]],mus[pr[:,1]],np.where(fl[pr[:,0]]==fl[pr[:,1]],b.midx['bundle'],b.midx['fascia'])])
    near=lambda a,c,r: a[cKDTree(X[c]).query(X[a])[0]<r*S]
    stuck=np.isin(fl,g.choice(nb,nb-4,replace=False)); T(mus[~stuck],caps,'origin',95,k=1,p=.5); T(mus[stuck],caps,'insert',95,k=2); T(near(mus,man,150),man,'tendon',150,k=2); side_=mus[X[mus][:,2]>-170*S]; T(side_,brain,'teth',130,k=1,p=.11); [T(side_,o,'teth',130,k=1,p=.03) for o in OL.values()]; T(mus,mou,'teth',110,k=1,p=.3)
    M(oes,'mouth',hb,1.9); T(oes[:6],mou,'root',120,k=3); T(oes,brain,'teth',70,k=1,p=.06)
    M(gl,'gland',52*S,1.7); T(gl,np.concatenate([mou,caps]),'teth',125,k=1,p=.45); M(air,'gland',hm,1.35); T(air,brain,'teth',120,k=1,p=.30)
    fr=brain[scan(X[brain])[:,0]<-110]; T(near(brain,mou,130),mou,'stalk',130,k=1,p=.5)
    M(ant,'limb',44*S,1.8); T(ant[al<90*S],caps,'limb',170,k=3)
    for nm,sg in SIDES:
        o=OL[nm]; T(o,brain,'lobe',78,k=4); e0=X[o][np.argmax(X[o][:,1]*sg)]; e=X[eyes][X[eyes][:,1]*sg>0]; e1=e[np.argmin(np.linalg.norm(e-e0,axis=1))]; pn,_=b.tube('optic_nerve',[e0+np.array([0,sg*14*S,0]),.5*(e0+e1)+np.array([0,0,-20*S]),e1-np.array([0,sg*36*S,0])],15*S,h=hb,r=.34*hb); X2=b.pts(); b.mesh(pn,'nerve',reach=1.9*R(hb),X=X2); b.tie(pn[:3],o,'nerve',X=X2,reach=90*S/b.h,k=3); b.tie(pn[-4:],eyes,'nerve',X=X2,reach=110*S/b.h,k=3)
    # truth, measured on the finished specimen, to the outside of the tissue as the microscope shows it
    B=X[brain]; inC=np.isin(np.concatenate(b.F)[brain],[b.feats['calyx_left'],b.feats['calyx_right']]); wid=lambda y:float(np.percentile(y,99.85)-np.percentile(y,.15)+1.5*hb); w_c=wid(B[inC][:,1]); tips=np.r_[X[OL['left']][:,1],X[OL['right']][:,1]]; w_b=float(np.ptp(tips)+1.0*hb)
    c,si=np.cos(np.radians(yaw)),np.sin(np.radians(yaw))
    low=min((x[:,2]-.9*r).min() for x,r in zip(b.X,b.R))
    for k in range(len(b.X)): x=b.X[k]; b.X[k]=np.c_[c*x[:,0]-si*x[:,1]+offset[0],si*x[:,0]+c*x[:,1]+offset[1],x[:,2]-low]
    return b.save(path,dict(species='Pogonomyrmex barbatus',sex='worker',scale=scale,yaw=yaw,soft=soft,seed=seed,offset=list(offset),antenna=antenna,calyx=calyx,calyx_width_um=round(w_c),brain_width_um=round(w_b),calyx_ratio=round(w_c/w_b,3),cyst=cyst,lobes=lobes,head_width_um=round(HEAD_WIDTH*S),scan_enlarged=round(SCAN_TO_HEAD*S,3),scan='Pogonomyrmex pima, Zenodo 8404257, CC0',counts={o['name']:int(sum((q==k).sum() for q in b.O)) for k,o in enumerate(b.organs)}))
if __name__=='__main__': import sys; t=build(sys.argv[1]); print({k:v for k,v in t.items() if k not in('feats','organs')})
