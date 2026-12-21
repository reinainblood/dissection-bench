"""Female sand fly (Phlebotomus), lying on its ventral side, head to +x. Sizes from the CLIMOS film plate and standard keys."""
import numpy as np
from kit import *
REGIONS=['stomodeal_valve','thoracic_midgut','abdominal_midgut','hindgut']
def draw(seed):
    """hidden variables, kept biologically possible: eggs ripen only as the meal is digested, so a freshly fed fly is never gravid; and parasites inside a fresh blood clot
    cannot be seen through the wall by anyone, so a colony there moves to another region when the meal is fresh"""
    g=np.random.default_rng(1000+seed); reg=str(g.choice(REGIONS,p=[.36,.28,.24,.12])); inten=str(g.choice(['none','light','moderate','heavy'],p=[.16,.28,.28,.28]))
    d=dict(seed=int(seed),scale=float(round(g.uniform(.93,1.08),3)),yaw=float(round(g.uniform(-18,18),1)),soft=float(round(g.uniform(.9,1.12),3)),infection=(reg,inten),meal=str(g.choice(['none','late','fresh'],p=[.3,.4,.3])),gravid=bool(g.random()<.4),offset=(float(round(g.uniform(-350,350))),float(round(g.uniform(-350,350)))))
    if d['meal']=='fresh': d['gravid']=False; d['infection']=(str(g.choice(['stomodeal_valve','thoracic_midgut','hindgut'])) if reg=='abdominal_midgut' else reg,inten)
    return d
def build(path,seed=1,scale=1.0,yaw=0.0,soft=1.0,offset=(0,0),infection=('stomodeal_valve','heavy'),meal='late',gravid=False,parous=False):
    b=Body(25*scale,seed); h=b.h; S=scale; g=b.rng
    # materials: k, break strain, mN per unit strain per bond
    b.mat('cut',.85,.32,2.6); b.mat('segm',.55,.42,.42); b.mat('neck',.5,.40,.34); b.mat('limb',.6,.38,.30); b.mat('gut',.88,1.35*soft,.115); b.mat('valve',.88,1.25*soft,.12); b.mat('mt',.5,1.1,.05); b.mat('teth',.05,.40,.012); b.mat('fat',.08,.32,.010); b.mat('root',.9,2.4,.35); b.mat('vtm',.88,1.02*soft,.11); b.mat('musc',.7,.5,1.2); b.mat('wing',.8,.5,.5); b.mat('ov',.4,.8,.06)
    b.organ('abdomen_wall',(.90,.86,.77),9,.65,9,gloss=.5,noise=.35,hair=70,hairy=.4,hair_color=(1.,.99,.95)); b.organ('terminal_segments',(.84,.77,.66),5,.45,9,gloss=.5,hair=60,hairy=.3,hair_color=(1.,.99,.95)); b.organ('thorax',(.76,.66,.60),9,.7,10,gloss=.35,noise=.5,hair=130,hairy=.6,hair_color=(1.,.98,.95)); b.organ('head',(.55,.46,.40),8,.7,10,noise=.5,hair=80,hairy=.4); b.organ('legs',(.88,.83,.74),8,.75,12,hair=40,hairy=.6,hair_color=(1.,.99,.95)); b.organ('wings',(.93,.95,.97),6,.8,14,clear=.32,gloss=.9)
    b.organ('foregut',(.86,.84,.74),.7,.42,4.6,gloss=.22,noise=.12); b.organ('stomodeal_valve',(.93,.86,.62),.8,.42,4.6,gloss=.22,noise=.12); b.organ('thoracic_midgut',(.90,.88,.78),.7,.42,4.6,gloss=.22,noise=.12); b.organ('abdominal_midgut',(.92,.86,.74),.6,.40,4.4,clear=.34); b.organ('hindgut',(.84,.80,.66),.8,.45,5.0,gloss=.22,noise=.12); b.organ('malpighian_tubules',(.93,.84,.45),.5,.45,5); b.organ('crop',(.80,.86,.86),.4,.45,5,clear=.35); b.organ('blood',(.55,.06,.05) if meal=='fresh' else (.34,.07,.04),.5,.6,7,fluid=True,gloss=.9); b.organ('fat_body',(.93,.90,.78),.3,.5,6,clear=.30); b.organ('ovaries',(.95,.93,.86),.5,.45,5); b.organ('parasites',(.36,.12,.62),.5,.8,12,gloss=.3,noise=.1)
    zc=205*S; ab=(-1500*S,-250*S)
    xs=np.array([-1640,-1500,-1300,-1000,-650,-380,-250])*S; rs=np.array([60,120,165,195,190,150,105])*S*(1.10 if meal=='fresh' else 1.0)
    f=lambda P: profile(P,xs,rs,.95,0,zc)
    seg=lambda P: 1.0+0.16*np.sign(np.sin(P[:,0]/(175*S)*2*np.pi))*0+0.0
    wall=b.shell('abdomen_wall',lambda P: np.maximum(f(P),np.maximum(-1395*S-P[:,0],P[:,0]+235*S)),(-1400*S,-230*S,0),(-230*S,230*S,430*S))
    term=b.fill('terminal_segments',lambda P: np.maximum(np.maximum(f(P),P[:,0]+1400*S),40*S-np.sqrt(P[:,1]**2+(P[:,2]-zc+5*S)**2)-200*S*(P[:,0]<-1590*S)),(-1660*S,-230*S,0),(-1400*S,230*S,430*S))
    cer=b.put('terminal_segments',[[-1660*S-k*h*.8,sg*35*S,zc+10*S] for sg in(-1,1) for k in range(4)])
    X=b.pts(); tw=0.84+0.26*(np.mod(X[wall][:,0]/S,165)/165); b.T[0]=np.clip(tw*128,1,255)
    tho=b.fill('thorax',lambda P: np.maximum(ell(P,(40*S,0,zc+45*S),(330*S,235*S,245*S)),62*S-np.sqrt(P[:,1]**2+(P[:,2]-(zc-5*S))**2)),(-300*S,-250*S,0),(380*S,250*S,500*S))
    head=b.fill('head',lambda P: np.minimum(ell(P,(530*S,0,zc-20*S),(125*S,165*S,140*S)),cap(P,(600*S,0,zc-70*S),(820*S,0,zc-150*S),34*S,16*S)),(400*S,-180*S,0),(850*S,180*S,420*S)); X=b.pts(); ey=np.abs(X[head][:,1])>95*S; b.T[-1][ey]=28
    # gut, one continuous tube from the pharynx to the rectum
    zg=zc-5*S; bl=rs.max(); rab={'fresh':120,'late':78,'none':52}[meal]*S; P0=[(500*S,0,zg),(330*S,0,zg)]; fg,_=b.tube('foregut',P0,18*S)
    va,_=b.tube('stomodeal_valve',[(315*S,0,zg),(255*S,0,zg)],30*S); tm,_=b.tube('thoracic_midgut',[(235*S,0,zg),(-60*S,6*S,zg),(-300*S,-8*S,zg)],[26*S,23*S,27*S])
    am,_=b.tube('abdominal_midgut',[(-322*S,-8*S,zg),(-420*S,0,zg),(-620*S,14*S,zg),(-820*S,4*S,zg),(-930*S,0,zg)],[34*S,rab*.8,rab,rab*.85,32*S],solid=False)
    hg,_=b.tube('hindgut',[(-952*S,0,zg),(-1080*S,26*S,zg-12*S),(-1220*S,-22*S,zg),(-1420*S,0,zg),(-1580*S,0,zg)],[30*S,28*S,28*S,30*S,28*S])
    cr,_=b.tube('crop',[(290*S,-30*S,zg-34*S),(150*S,-36*S,zg-48*S),(-120*S,-46*S,zg-60*S),(-360*S,-60*S,zg-66*S)],[10*S,14*S,30*S,20*S])
    if meal!='none': fb=b.fill('blood',lambda P: np.linalg.norm(P[:,1:]-[0,zg],axis=1)-np.interp(P[:,0],np.array([-900,-820,-620,-420,-340] if meal=='fresh' else [-790,-750,-640,-530,-490])*S,np.array([8,.80*rab/S,.95*rab/S,.72*rab/S,8] if meal=='fresh' else [8,.86*rab/S,.98*rab/S,.86*rab/S,8])*S)+1.2*h,(-900*S,-150*S,zg-150*S),(-330*S,150*S,zg+150*S))
    else: fb=np.array([],int)
    mts=[]
    for q,(sy,sz) in enumerate(((1,.4),(-1,.5),(1,-.6),(-1,-.5))):
        p=[(-945*S,sy*22*S,zg+sz*20*S)]; 
        for k in range(7): p.append((-945*S+(150*k*(1 if q%2 else -1)*.55+g.uniform(-20,20))*S,sy*(70+38*np.sin(k*1.7+q))*S,zg+sz*(70+30*np.cos(k*2.1))*S))
        m,_=b.tube('malpighian_tubules',p,9*S,r=.45*h); mts.append(m)
    ovs=[b.fill('ovaries',lambda P,sy=sy: ell(P,(-1090*S,sy*82*S,zc+30*S),((210 if gravid else 120)*S,48*S,55*S)),(-1320*S,sy*82*S-60*S,zc-40*S),(-860*S,sy*82*S+60*S,zc+100*S)) for sy in(-1,1)]
    X=b.pts(); occ=cKDTree(X[np.concatenate([fg,va,tm,am,hg,cr,fb,wall,*mts,*ovs]).astype(int)])
    G=b.grid((-1380*S,-200*S,0),(-270*S,200*S,420*S),h*1.35); G=G[(f(G)<-1.1*h)]; d,_=occ.query(G); G=G[(d>1.0*h)&(g.random(len(G))<.72)]; fat=b.put('fat_body',G,r=.62*h)
    par=[]; npar=0; reg,inten=infection
    if inten!='none':
        lo,hi={'light':(10,19),'moderate':(40,61),'heavy':(115,151)}[inten]; npar=m=int(g.integers(lo,hi)); X=b.pts(); n1=int(.7*m); src={'stomodeal_valve':(va,tm[:len(tm)//5]),'thoracic_midgut':(tm,tm),'abdominal_midgut':(am,am),'hindgut':(hg[:int(len(hg)*.45)],)*2}[reg]; q=np.r_[g.choice(src[0],n1),g.choice(src[1],m-n1)]; c=X[q]; ax=np.array([X[src[0]][np.abs(X[src[0]][:,0]-u)<1.6*h].mean(0) if (np.abs(X[src[0]][:,0]-u)<1.6*h).sum()>3 else [u,0,zg] for u in c[:,0]]); ro=c-ax; ro/=np.linalg.norm(ro,axis=1)[:,None]+3; c=c-ro*13*S+g.normal(0,4*S,(m,3)); par=b.put('parasites',c,r=6.4*S,feat='parasites')
    X=b.pts()
    for a,m in((wall,'cut'),(term,'cut'),(cer,'cut'),(tho,'musc'),(head,'cut'),(fg,'gut'),(va,'valve'),(tm,'gut'),(am,'gut'),(hg,'gut'),(cr,'mt'),(fb,'fat'),(fat,'fat')): b.mesh(a,m,X=X)
    for m in mts: b.mesh(m,'mt',X=X)
    for o in ovs: b.mesh(o,'ov',X=X)
    T=lambda *a,**k: b.tie(*a,X=X,**k)
    T(term,wall,'segm',k=4,reach=2.1); T(cer,term,'cut',k=3); T(wall[X[wall][:,0]>-300*S],tho,'musc',reach=3.2,k=3); T(head[X[head][:,0]<470*S],tho,'neck',reach=5.5,k=2)
    for a,c,m in((fg,va,'valve'),(va,tm,'vtm'),(tm,am,'gut'),(am,hg,'gut'),(cr,va,'mt')): T(a,c,m,reach=2.0,k=4)
    for m in mts: T(m[:6],hg[:12],'mt',reach=3,k=2)
    T(fg[:12],head,'root',reach=2.4,k=3); T(hg[X[hg][:,0]<-1430*S],term,'root',reach=2.4,k=4); T(fb,am,'fat',k=1,p=.3)
    for o in ovs: T(o,wall,'teth',p=.2,k=1,reach=3); T(o[:10],term,'teth',reach=5,k=2)
    for a in (am,hg,*mts): T(a,wall,'teth',p=.035,k=1,reach=6); T(a,fat,'teth',p=.07,k=1,reach=2.4)
    T(tm,tho,'teth',p=.07,k=1,reach=3); T(fat,wall,'fat',p=.4,k=1,reach=2.2); 
    if len(par): T(par,np.concatenate([va,tm,am,hg]),'gut',k=2,reach=2)
    # legs and wings
    for sy in(-1,1):
        for q,x0 in enumerate((150,30,-90)):
            p=[(x0*S,sy*175*S,zc-70*S),((x0+60-70*q)*S,sy*430*S,zc+60*S),((x0+120-190*q)*S,sy*800*S,40*S),((x0+180-330*q)*S,sy*1240*S,26*S)]; a,_=b.tube('legs',p,[16*S,13*S,10*S,8*S],r=.5*h); X2=b.pts(); b.mesh(a,'limb',X=X2); b.tie(a[:5],tho,'limb',reach=3,k=3,X=X2)
        n=26; W=[(x0,sy*(150+yy),zc/S+215-0.10*yy) for x0 in range(-1250,60,int(h/S*1.15)) for yy in range(0,460,int(h/S*1.15)) if ((x0+560)/690)**2+((yy-225)/(225))**2<1]; a=b.put('wings',np.array(W)*S,r=.62*h); X2=b.pts(); b.mesh(a,'wing',reach=1.75,X=X2); rt=a[np.argsort(-X2[a][:,0])[:10]]; b.tie(rt,tho,'limb',reach=7,k=3,X=X2)
    c,si=np.cos(np.radians(yaw)),np.sin(np.radians(yaw)); 
    for q in range(len(b.X)): x=b.X[q]; b.X[q]=np.c_[c*x[:,0]-si*x[:,1]+offset[0],si*x[:,0]+c*x[:,1]+offset[1],x[:,2]]
    return b.save(path,dict(species='Phlebotomus papatasi',sex='female',infection_region=reg if inten!='none' else 'none',infection_intensity=inten,parasites=npar,meal=meal,gravid=gravid,scale=scale,yaw=yaw,soft=soft,seed=seed,offset=list(offset)))
if __name__=='__main__': import sys; t=build(sys.argv[1]); print({k:v for k,v in t.items() if k not in('feats','organs')})
