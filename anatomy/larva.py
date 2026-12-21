"""Third-instar Drosophila melanogaster larva, dorsal side up, head to -x, tail to +x (the side the scissors arm works from, as in the film).
Wall = one shell of cuticle and, under it, one layer of segmental muscle fibres. Sizes from the Manchester Fly Facility film and standard larval atlases."""
import numpy as np
from kit import *
SEG=np.array([-1640,-1440,-1210,-950,-630,-300,30,360,690,1010,1310],float)   # borders T1|T2|T3|A1..A7|A8
NAMES=['T2','T3','A0','A1','A2','A3','A4','A5','A6','A7']                      # segment between SEG[i] and SEG[i+1]: T1 T2 T3 A1..A7
NAMES=['T1','T2','T3','A1','A2','A3','A4','A5','A6','A7']
PX=np.array([-1850,-1790,-1700,-1560,-1440,-1210,-950,-500,0,500,1010,1310,1500,1650,1760,1830,1850],float)
PR=np.array([52,95,140,190,228,292,340,392,418,424,404,352,296,240,188,130,96],float)
FIBRES=['none']+[f'A{k}_{s}' for k in (2,3,4,5) for s in ('left','right')]
def draw(seed):
    g=np.random.default_rng(seed); return dict(scale=round(float(g.uniform(.92,1.08)),3),yaw=round(float(g.uniform(-18,18)),1),soft=round(float(g.uniform(.88,1.12)),3),offset=(round(float(g.uniform(-350,350))),round(float(g.uniform(-350,350)))),
        sex=str(g.choice(['male','female'])),wasp=str(g.choice(['none','live_egg','melanised_capsule'])),fibres=str(g.choice(FIBRES)) if g.random()<.8 else 'none')
def build(path,seed=1,scale=1.0,yaw=0.0,soft=1.0,offset=(0,0),sex='male',wasp='none',fibres='A3_left'):
    S=scale; b=Body(40*S,seed); h=b.h; g=b.rng; SQ=.93
    # materials: k, break strain, mN per unit strain per bond
    w=.5+.5*soft; b.mat('cut',.45,.76*w,.070); b.mat('fib',.25,.64*w,.045); b.mat('att',.10,1.04*w,.030); b.mat('end',.85,.60,.40); b.mat('gut',.88,1.30*soft,.085); b.mat('thin',.85,1.20*soft,.085); b.mat('fat',.65,1.50*soft,.030); b.mat('gland',.70,1.0*soft,.035)
    b.mat('teth',.06,.45,.010); b.mat('tra',.80,.45,.060); b.mat('twig',.25,.70,.020); b.mat('cns',.55,.60,.050); b.mat('nerve',.10,.60,.012); b.mat('root',.80,1.3,.20); b.mat('hard',.95,1.5,1.5)
    sk=dict(gloss=.75,noise=.22); WALL=(.90,.86,.73)
    for n in ('dorsal_cuticle','flank_cuticle','ventral_cuticle'): b.organ(n,WALL,1.8,.60,10,clear=.32,**sk)
    b.organ('muscle',(.78,.82,.845),1.1,.42,6.0,clear=.34,gloss=.5,noise=.30)
    b.organ('head_end',(.84,.80,.68),8,.65,10,clear=.34,**sk); b.organ('tail_end',(.90,.86,.73),8,.65,10,clear=.34,**sk); b.organ('mouth_hooks',(.07,.05,.04),20,.8,14,gloss=.9); b.organ('spiracles',(.86,.42,.10),12,.7,12,gloss=.8)
    b.organ('foregut',(.84,.80,.68),.7,.42,4.6); b.organ('midgut',(.83,.735,.56),.6,.42,4.6,gloss=.7,noise=.45); b.organ('hindgut',(.84,.79,.66),.7,.42,4.6); b.organ('malpighian_tubules',(.92,.86,.58),.5,.45,5); b.organ('salivary_glands',(.82,.85,.84),.5,.45,5,gloss=.7)
    b.organ('fat_body',(.93,.87,.70),.4,.45,5,gloss=.55,noise=.40); b.organ('gonads',(.585,.645,.655),.5,.45,5,gloss=1.0,noise=.05); b.organ('cns',(.94,.93,.88),.5,.42,4.6); b.organ('trachea',(.91,.955,.99),3,.6,9,gloss=1.0,noise=.1)
    b.organ('wasp',(.90,.92,.86) if wasp!='melanised_capsule' else (.13,.07,.04),1.2,.6,8,gloss=.95 if wasp!='melanised_capsule' else .45,noise=.1 if wasp!='melanised_capsule' else .6)
    amp=1+g.normal(0,.012,len(PX)); wob=g.uniform(0,6.28,3)
    def R(x): x=np.asarray(x,float)/S; r=np.interp(x,PX,PR*amp); return r*(1-.050*np.exp(-((x[...,None]-SEG)/38)**2).sum(-1)+.010*np.sin(x/210+wob[0]))*S
    BF=.80; sag=lambda c: np.where(c>0,c,-BF*np.tanh(-1.9*np.minimum(c,0))/np.tanh(1.9))     # the belly rests flat on the dish
    Z=lambda x: R(x)*SQ*BF+6*S
    def at(x,th,d): """point d under the skin at angle th from the dorsal midline (+ = +y side)"""; r=R(x)-d; return np.c_[np.broadcast_to(x,np.shape(r*th)),r*np.sin(th),Z(x)+SQ*r*sag(np.cos(th))]
    # -- skin: rings along the meridian ------------------------------------
    xs=np.linspace(-1845*S,1848*S,4000); L=np.r_[0,np.cumsum(np.hypot(np.diff(xs),np.diff(R(xs))))]; X0=np.interp(np.arange(.3*h,L[-1],.93*h),L,xs); dg=np.pi/180
    P={k:[] for k in('dorsal_cuticle','flank_cuticle','ventral_cuticle','head_end','tail_end')}; Tn={k:[] for k in P}; first=set(int(np.argmin(np.abs(X0-(q+28)*S))) for q in SEG[2:])|set(int(np.argmin(np.abs(X0-(q+60)*S))) for q in SEG[2:])
    for q,x in enumerate(X0):
        n=max(5,int(round(2*np.pi*R(x)/(.95*h)))); th=(np.arange(n)+.5)/n*2*np.pi; th=(th+np.pi)%(2*np.pi)-np.pi; p=at(np.full(n,x),th,.5*h); a=np.abs(th)
        o=np.where(a<52*dg,'dorsal_cuticle',np.where(a>122*dg,'ventral_cuticle','flank_cuticle')); o=np.where(x<SEG[1]*S,'head_end',np.where(x>1400*S,'tail_end',o)); t=np.ones(n)
        if q in first: t[a>128*dg]=.50                              # denticle belts at the front of each segment, belly side
        if np.min(np.abs(SEG*S-x))<.5*h: t=t*1.22                   # segment folds
        for k in P: m=o==k; P[k].append(p[m]); Tn[k].append(t[m])
    W={k:b.put(k,np.concatenate(P[k]),tint=np.concatenate(Tn[k]),jit=.04) for k in P}
    ends=[b.put('head_end',at(np.full(5,-1838*S),np.arange(5)*1.256,40*S)),b.put('tail_end',np.r_[at(np.full(5,1842*S),np.arange(5)*1.256,62*S),at(np.full(9,1846*S),np.arange(9)*.698,30*S)])]
    # -- muscle: every segment has its own fibres, two particles wide ------
    M=[];Mt=[];Mf=[];Mx=[];Mth=[];Fib=[]; fid=0; seg_gap,side_gap=(None,None) if fibres=='none' else (fibres.split('_')[0],fibres.split('_')[1]); site=[]
    for s in range(1,len(SEG)-1):
        a0,a1=SEG[s]*S,SEG[s+1]*S; nx=max(4,int(round((a1-a0)/(.95*h)))); xx=a0+(np.arange(nx)+.5)/nx*(a1-a0); xx=(xx-(a0+a1)/2)*.965+(a0+a1)/2; rm=R((a0+a1)/2)-.5*h-.9*h; nf=int(round(2*np.pi*rm/(2.15*h)/2))*2
        for sy in (1,-1):
            for f in range(nf//2):
                c=(f+.5)/(nf/2)*np.pi; ventral=c>118*dg; side='right' if sy>0 else 'left'; missing=NAMES[s]==seg_gap and side==side_gap
                # the missing fibres: ventral longitudinal muscles next to the midline, the pair numbered 7 and 6 in the atlases
                rank=nf//2-1-f; tone=g.uniform(.80,1.12)
                if missing and 1<=rank<=2: fid+=1; continue
                for e in (-1,1):
                    th=sy*(c+e*.42*h/rm); p=at(xx,np.full(nx,th),1.40*h); M.append(p); Mt.append(np.full(nx,tone*(1.06 if e>0 else .90))); Fib.append(np.full(nx,fid)); Mx.append(np.full(nx,s)); near=NAMES[s]==seg_gap and side==side_gap and rank<=4; Mf.append(np.full(nx,1 if near else (2 if NAMES[s] in('A5','A6','A7') and rank<=3 else 0)))
                fid+=1
    M=np.concatenate(M); Mt=np.concatenate(Mt); Fib=np.concatenate(Fib); Mf=np.concatenate(Mf); Ms=np.concatenate(Mx); mus=b.put('muscle',M,tint=Mt,jit=.03); F=b.F[-1]
    for k,n in ((1,'gap_site'),(2,'belly_floor')): b.feat(n); F[Mf==k]=b.feats[n]
    # -- ends: pharynx with mouth hooks, spiracles --------------------------
    hz=lambda x: float(Z(np.array([x*S]))[0]); hooks=[]
    for sy in(-1,1): hooks.append(b.tube('mouth_hooks',[(-1846*S,sy*16*S,hz(-1840)-8*S),(-1740*S,sy*34*S,hz(-1740)+4*S),(-1590*S,sy*40*S,hz(-1590))],[8*S,15*S,9*S],r=.40*h)[0])
    br=b.put('mouth_hooks',[[-1700*S,y*S,hz(-1700)] for y in(-14,14)],r=.40*h); phx=b.fill('head_end',lambda P: ell(P,(-1650*S,0,hz(-1650)-10*S),(165*S,92*S,80*S)),(-1830*S,-100*S,0),(-1480*S,100*S,330*S),skin=False,h=h*1.25,r=.50*h)
    sp=[b.tube('spiracles',[(1800*S,sy*38*S,hz(1800)+70*S),(1905*S,sy*42*S,hz(1800)+92*S)],[18*S,14*S],r=.50*h)[0] for sy in(-1,1)]
    # -- gut ---------------------------------------------------------------
    zc=lambda x: Z(np.asarray(x)*S)/S; ph=g.uniform(0,6.28,6)
    def lane(x0,x1,y,dz,amp,wl,p): x=np.linspace(x0,x1,max(3,int(abs(x1-x0)/45))); return np.c_[x,y+amp*np.sin(x/wl*6.283+p),zc(x)+dz+.45*amp*np.cos(x/wl*6.283+p*1.3)]
    fg,_=b.tube('foregut',np.r_[[(-1560,0,zc(-1560)-10)],[(-1300,6,zc(-1300)-10)],[(-1010,0,zc(-1010)-5)]]*S,17*S,r=.5*h); pv=b.fill('foregut',lambda P: ell(P,(-965*S,0,zc(-965)*S),(72*S,66*S,62*S)),(-1050*S,-80*S,0),(-880*S,80*S,700*S),skin=True)
    A=lane(-880,930,-118,62,60,430,ph[0]); B=lane(985,-420,128,48,62,400,ph[1]); C=lane(-470,820,-20,-40,78,360,ph[2]); D=lane(790,-60,60,-128,74,390,ph[3]); Ee=lane(-110,1060,-70,-140,52,470,ph[4])
    G=np.r_[[(-915,0,zc(-915))],A,[(1015,10,zc(1015)+55)],B,[(-505,70,zc(-505)+10)],C,[(850,40,zc(850)-90)],D,[(-130,0,zc(-130)-145)],Ee]
    k=np.ones(3)/3; G=np.c_[[np.r_[G[0,q],np.convolve(G[:,q],k,'valid'),G[-1,q]] for q in range(3)]].T; G[:,2]=np.maximum(G[:,2],115); mg,ms=b.tube('midgut',G*S,np.interp(np.arange(len(G)),[0,3,len(G)*.5,len(G)-1],[44,57,52,44])*S,solid=False)
    fr=.5+.5*np.sin(ms/(330*S)+ph[3]); b.T[-1]=np.clip((.86+.30*fr)*128,1,255)                       # food patches: tan to cream along the tube
    hg,_=b.tube('hindgut',np.r_[[(1090,10,zc(1060)-105)],[(1200,52,zc(1200)-40)],[(1330,10,zc(1330)-10)],[(1620,0,zc(1620)+10)],[(1800,0,zc(1800)-20)]]*S,[30*S,27*S,27*S,26*S,22*S],r=.5*h)
    cae=[b.tube('midgut',np.array([(-925+0*q,40*np.cos(q*1.57+.8),zc(-925)+40*np.sin(q*1.57+.8)),(-1010,105*np.cos(q*1.57+.8),zc(-1010)+100*np.sin(q*1.57+.8)),(-1120,125*np.cos(q*1.57+.8),zc(-1120)+105*np.sin(q*1.57+.8))])*S,15*S,r=.46*h)[0] for q in range(4)]
    mts=[]
    for q in range(4):
        sy=1 if q%2 else -1; d=1 if q<2 else -1; x=1080+d*np.arange(9)*(-95 if d>0 else -26)*1.0; x=np.clip(x,200,1290); m,_=b.tube('malpighian_tubules',np.c_[x,sy*(45+np.arange(9)*16+26*np.sin(np.arange(9)*1.9+ph[4]+q)),zc(x)-70+60*np.sin(np.arange(9)*1.2+q)+20*q]*S,10*S,r=.42*h); mts.append(m)
    # -- glands, nervous system, fat, gonads, air tubes ----------------------
    sg=[]
    for sy in(-1,1): x=np.linspace(-1420,-560,14); sg.append(b.tube('salivary_glands',np.c_[x,sy*np.interp(x,[-1420,-1200,-560],[28,95,165]),zc(x)-np.interp(x,[-1420,-1100,-560],[40,60,20])]*S,np.interp(x,[-1420,-1250,-800,-560],[16,40,52,30])*S,solid=False)[0])
    X=b.pts(); fz=lambda x: 6*S+(Z(x)-SQ*BF*R(x))  # inside of the belly
    br2=[b.fill('cns',lambda P,sy=sy: ell(P,(-1105*S,sy*62*S,zc(-1105)*S-95*S),(70*S,62*S,62*S)),(-1180*S,sy*62*S-70*S,0),(-1030*S,sy*62*S+70*S,400*S)) for sy in(-1,1)]
    vnc,_=b.tube('cns',[(-1070*S,0,150*S),(-900*S,0,128*S),(-640*S,0,118*S)],[46*S,50*S,20*S])
    fats=[]
    for sy in(-1,1):
        x=np.arange(-1180,1470,.96*h/S); pts=[]
        for d in (3.0,3.95):
            for xx in x:
                r=float(R(np.array([xx*S]))[0])-d*h; n=int(np.pi*r/(.98*h)); th=(np.arange(n)+.5)/n*np.pi; lo=(33+9*np.sin(xx/170+ph[0]*sy)+(12 if d>3 else 0)); hi=(137+9*np.sin(xx/140+ph[1]*sy)-(14 if d>3 else 0)); ok=(th>lo*dg)&(th<hi*dg)&((np.sin(xx/115+ph[2])*np.sin(th*7+xx/260+ph[3]*sy))<.62); th=th[ok]
                if len(th): pts.append(at(np.full(len(th),xx*S),sy*th,d*h))
        pts=np.concatenate(pts); d,_=cKDTree(X).query(pts); fats.append((sy,pts[d>.80*h]))
    gx=535*S; gon=[]; size=(112,62,44) if sex=='male' else (36,34,30); cs=[]
    for sy in(-1,1):
        c=at(np.array([gx+g.uniform(-40,40)*S]),np.array([sy*g.uniform(80,92)*dg]),5.45*h if sex=='male' else 5.10*h)[0]; cs.append(c)
        gon.append(b.fill('gonads',lambda P,c=c: ell(P,c,(size[0]*S,size[2]*S,size[1]*S)),c-size[0]*1.2*S,c+size[0]*1.2*S,h=(.80 if sex=='male' else .55)*h,r=(.46 if sex=='male' else .36)*h,skin=sex=='male'))
    fat=[]
    for (sy,p),c in zip(fats,cs):   # the gonad sits in a hollow on the inner face of its fat lobe
        q=p-c; nearer=np.hypot(p[:,1],(p[:,2]-Z(p[:,0]))/SQ)<R(p[:,0])-3.4*h; p=p[~(nearer&((q[:,0]/(size[0]*S+.7*h))**2+(q[:,2]/(size[1]*S+.7*h))**2<1))]; fat.append(b.put('fat_body',p,jit=.20,tint=.94+.12*np.sin(p[:,0]/(90*S)+ph[5])))
    tr=[];tw=[]
    for sy in(-1,1):
        x=np.linspace(1800,-1380,70); th=sy*(38*dg+.05*np.sin(x/150)); p=at(x*S,th,2.15*h); p[0]=[1800*S,sy*38*S,hz(1800)*1.0+52*S]; a,_=b.tube('trachea',p,11*S,h=.60*h,r=.32*h); tr.append(a)
        for q,xx in enumerate(SEG[2:]+95):
            x1=np.full(6,(xx)*S)+np.linspace(0,60,6)*S*np.sin(q); a,_=b.tube('trachea',at(x1,sy*np.linspace(42,96,6)*dg,2.10*h),6*S,h=.6*h,r=.20*h); tw.append((a,tr[-1]))
    wp=np.array([],int)
    if wasp!='none':
        wx,wy=g.uniform(930,1010)*S,g.uniform(-70,70)*S; wz=95*S+6*S+ (22*S); an=g.uniform(-.5,.5); ca,sa=np.cos(an),np.sin(an)
        if wasp=='live_egg': f=lambda P: cap(P,(wx-95*S*ca,wy-95*S*sa,wz),(wx+95*S*ca,wy+95*S*sa,wz),42*S,30*S)
        else: f=lambda P: ell(P,(wx,wy,wz),(104*S,70*S,50*S))
        wp=b.fill('wasp',f,(wx-170*S,wy-150*S,wz-70*S),(wx+170*S,wy+150*S,wz+70*S),h=.8*h,r=.46*h,feat='wasp_body')
    # -- bonds -------------------------------------------------------------
    X=b.pts(); allw=np.concatenate([W[k] for k in W]); b.mesh(allw,'cut',reach=1.52,X=X); b.tie(np.concatenate(ends),allw,'cut',reach=1.9,k=4,X=X)
    for e in ends: b.mesh(e,'cut',X=X)
    pr=cKDTree(X[mus]).query_pairs(1.5*h,output_type='ndarray'); pr=pr[Fib[pr[:,0]]==Fib[pr[:,1]]]; b.B.append(np.c_[mus[pr[:,0]],mus[pr[:,1]],np.full(len(pr),b.midx['fib'])])
    b.tie(mus,allw,'att',reach=1.45,k=3,X=X); T=lambda *a,**k: b.tie(*a,X=X,**k)
    for a,m in((fg,'thin'),(pv,'gut'),(mg,'gut'),(hg,'thin'),(br2[0],'cns'),(br2[1],'cns'),(vnc,'cns'),(phx,'end'),(br,'hard')): b.mesh(a,m,X=X)
    for a in cae: b.mesh(a,'thin',X=X); T(a[:8],np.r_[mg[:30],pv],'thin',reach=2.2,k=2)
    for a in mts: b.mesh(a,'tra',X=X); T(a[:4],np.r_[mg[-14:],hg[:10]],'tra',reach=4,k=2)
    for a in sg: b.mesh(a,'gland',X=X); T(a[:6],phx,'gland',reach=3.2,k=2)
    for a in hooks: b.mesh(a,'hard',X=X); T(a,phx,'end',reach=2.2,k=2)
    T(br,np.concatenate(hooks),'hard',reach=2,k=3); T(phx,W['head_end'],'end',reach=2.6,k=2); T(fg[:10],phx,'root',reach=2.4,k=4); T(fg[-10:],pv,'thin',reach=2.2,k=4); T(pv[X[pv][:,0]>-935*S],mg[:24],'gut',reach=2.2,k=4); T(mg[-16:],hg[:16],'gut',reach=2.6,k=4); T(hg[X[hg][:,0]>1660*S],np.r_[W['tail_end'],ends[1]],'root',reach=3.2,k=3)
    for a in sp: b.mesh(a,'hard',X=X); T(a[:8],np.r_[W['tail_end'],ends[1]],'end',reach=3.0,k=3)
    for a in br2: T(a,vnc,'cns',reach=2.2,k=3)
    T(br2[0],br2[1],'cns',reach=1.9,k=2); T(vnc,mus,'nerve',p=.22,k=1,reach=2.6); T(np.concatenate(br2),fg,'teth',p=.1,k=1,reach=2.5)
    for a in fat: b.mesh(a,'fat',reach=1.75,X=X); T(a,mus,'teth',p=.05,k=1,reach=2.0); T(a,np.r_[mg,mg],'teth',p=.05,k=1,reach=2.2)
    for a in gon: b.mesh(a,'fat',reach=1.5,X=X); T(a,np.concatenate(fat),'fat',p=.8,k=2,reach=2.0)
    for a in tr: b.mesh(a,'tra',X=X); T(a,mus,'twig',p=.10,k=1,reach=2.0); T(a[:4],np.concatenate(sp),'tra',reach=2.6,k=2)
    for a,t0 in tw: b.mesh(a,'tra',X=X); T(a[:2],t0,'tra',reach=2.2,k=2); T(a[2:],mus,'twig',p=.45,k=1,reach=2.0); T(a[-2:],np.concatenate(fat),'teth',p=.5,k=1,reach=2)
    T(mg,mus,'teth',p=.020,k=1,reach=3.5); T(mg,mg,'teth',p=.0); T(np.concatenate(sg),mus,'teth',p=.03,k=1,reach=4)
    if len(wp): b.mesh(wp,'end',reach=1.5,X=X); T(wp,mus,'teth',p=.12,k=1,reach=2.6)
    c,si=np.cos(np.radians(yaw)),np.sin(np.radians(yaw))
    for q in range(len(b.X)): x=b.X[q]; b.X[q]=np.c_[c*x[:,0]-si*x[:,1]+offset[0],si*x[:,0]+c*x[:,1]+offset[1],x[:,2]]
    return b.save(path,dict(species='Drosophila melanogaster',stage='third instar, wandering',sex=sex,wasp=wasp,fibres=fibres,scale=scale,yaw=yaw,soft=soft,offset=list(offset),seed=seed))
if __name__=='__main__': import sys; t=build(sys.argv[1]); print({k:v for k,v in t.items() if k not in('feats','organs')})
