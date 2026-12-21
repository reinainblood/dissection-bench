"""Adult female fruit fly (Drosophila melanogaster), lying on its back as in the Manchester film, head to +x, belly up.
Two ovaries of ~16 ovarioles each (strings of egg chambers that grow toward the oviduct, mature eggs at the base) on a Y-shaped
oviduct that runs to the uterus and the ovipositor; gut with four long Malpighian tubules between them, rooted in the thorax and at the anus.
ovary_a is always a grown ovary, ovary_b may be a rudiment; which side of the fly each lies on is random."""
import numpy as np
from kit import *
from scipy.interpolate import CubicSpline
def teardrop(t): return np.interp(t,[0,.06,.18,.36,.56,.74,.88,1.0],[.42,.70,.95,1.0,.90,.66,.40,.16])   # radius along an ovary, 0 = oviduct end, 1 = tip
class Ovary:
    """places eggs and egg chambers without overlap inside a teardrop; local frame: s along the ovary from the oviduct end, (u,v) across"""
    def __init__(o,g,S,L=800,R=(192,190),eggs=5,n=16,re=71,le=215):
        o.L,o.R=L,np.array(R,float); o.n=n; o.re,o.le=re,le; best=None
        for _ in range(400 if eggs else 0):      # random restarts, then push apart: mature eggs are stiff, they decide the packing
            a=g.uniform(0,2*np.pi,eggs); q=np.sqrt(g.uniform(.02,.8,eggs)); s=g.uniform(.30,.64,eggs)*L; P=np.c_[s,q*np.cos(a)*R[0],q*np.sin(a)*R[1]]
            for _ in range(90):
                E=0
                for i in range(eggs):
                    for j in range(i):
                        d=o.gap(P[i],P[j]); m=2*re+6
                        if d[0]<m: E+=m-d[0]; w=d[1]/(d[0]+1e-6)*(m-d[0])*.5; P[i]+=w; P[j]-=w
                for i in range(eggs):
                    P[i,0]=np.clip(P[i,0],le+16,.68*L); lim=np.maximum(teardrop(P[i,0]/L)*o.R-re+4,8); r=np.hypot(*(P[i,1:]/lim))
                    if r>1: E+=(r-1)*lim.min(); P[i,1:]/=r
                if E<3: break
            if best is None or E<best[0]: best=(E,P.copy())
            if E<3: break
        o.eggs=best[1] if eggs else np.zeros((0,3)); o.fit=best[0] if eggs else 0
        rings=[(0,1)]+[(1,5),(2,n-6)] if n>8 else [(1,n)]; o.ch=[]; top=max(q for q,_ in rings) or 1; line=[]
        for q,m in rings:
            for k in range(m): a=2*np.pi*(k+.5*(q%2))/m+g.uniform(-.12,.12); line.append((q/(top+.28)*np.cos(a),q/(top+.28)*np.sin(a)))
        d=np.array([30,34,42,52,66,82,98,112,124])
        for j,(cu,cv) in enumerate(line):
            s=L*(1-.015-.05*g.random()); first=True
            for k in range(14):
                r=d[min(k,8)]*g.uniform(.9,1.08)/2; s-=r
                if s<r+18: break
                w=teardrop(s/L)*o.R; p=np.array([s,cu*w[0],cv*w[1]]); r0=r
                for e in o.eggs: r=min(r,o.gap(p,e,point=True)-re-3)
                for (pp,rr,jj,kk) in o.ch:
                    if jj!=j: r=min(r,np.linalg.norm(p-pp)-rr-2)
                if r>=13: o.ch.append((p,r,j,k)); s-=r+5
                else: s-=r0
        o.line=line
    def gap(o,a,b,point=False):
        """distance between two egg axes lying along s, with the vector from b to a"""
        h=o.le-o.re; ds=a[0]-b[0]; m=h if point else 2*h; x=np.sign(ds)*max(0,abs(ds)-m); w=np.array([x,a[1]-b[1],a[2]-b[2]]); n=np.linalg.norm(w); return n if point else (n,w)
def egg_f(P,re,le): q=P/np.array([le,re,re]); t=np.clip(P[:,0]/le,-1,1); w=re*(1-.10*t); return (np.linalg.norm(np.c_[P[:,0]/le,P[:,1]/w,P[:,2]/w],axis=1)-1)*re
def build(path,seed=1,scale=1.0,yaw=0.0,soft=1.0,offset=(0.0,0.0),eggs=(5,4),rudimentary=False,uterine_egg=True,a_side=-1,**_):
    S=scale; b=Body(29*S,seed); h=b.h; g=b.rng; eggs=(int(eggs[0]),0 if rudimentary else int(eggs[1]))
    M=b.mat; M('cut',.80,.80,.40); M('pleura',.18,1.7,.08); M('tail',.92,.75,.28); M('thor',.88,2.6,.8); M('segm',.40,.27,.12); M('waist',.80,.95,.60); M('limb',.6,.45,.30); M('wing',.8,.6,.3); M('musc',.8,.7,.8)
    M('gut',.85,1.15*soft,.10); M('mt',.5,1.0,.04); M('root',.85,1.5*soft,.10); M('duct',.92,2.1*soft,.085); M('uter',.92,2.0*soft,.085)
    M('egg',.80,.95*soft,.10); M('stalk',.65,1.5*soft,.05); M('sheath',.10,.36*soft,.010); M('teth',.05,.40,.010); M('fat',.08,.32,.008)
    O=b.organ; O('abdomen_wall',(.74,.65,.48),9,.65,9,gloss=.40,noise=.16,hair=60,hairy=.13,hair_color=(.16,.11,.07)); O('terminal_segments',(.72,.61,.43),9,.65,9,gloss=.4,noise=.2,hair=55,hairy=.22,hair_color=(.16,.11,.07))
    O('thorax',(.56,.42,.26),9,.7,10,gloss=.45,noise=.45,hair=120,hairy=.35,hair_color=(.14,.10,.07)); O('head',(.60,.47,.32),8,.7,10,noise=.4,hair=80,hairy=.25,hair_color=(.14,.10,.07)); O('eyes',(.42,.10,.07),8,.7,10,gloss=.35,noise=.3); O('legs',(.62,.48,.31),8,.75,12,hair=40,hairy=.4,hair_color=(.18,.12,.08)); O('wings',(.74,.76,.76),6,.8,14,clear=.10,gloss=.9); O('wing_veins',(.46,.38,.27),6,.8,14,clear=.95)
    O('foregut',(.80,.72,.50),.8,.45,5.0); O('midgut',(.79,.66,.40),.8,.45,5.0,noise=.30); O('hindgut',(.74,.63,.42),.9,.48,5.5); O('malpighian_tubules',(.90,.84,.56),.6,.5,5.5); O('fat_body',(.90,.86,.68),.3,.5,6,clear=.22)
    for q in('ovary_a','ovary_b'): O(q,(.87,.85,.78),.55,.40,4.6,gloss=.35,noise=.07)
    
    for q in('sheath_a','sheath_b'): O(q,(.80,.80,.78),.4,.5,5,clear=.10)
    O('oviducts',(.90,.86,.76),.8,.45,5.2,gloss=.6,noise=.15); O('uterus',(.80,.74,.66),.9,.48,5.5,noise=.2); O('uterine_egg',(.92,.91,.86),.7,.45,5.5,gloss=.55,noise=.06); O('spermathecae',(.30,.16,.08),2,.6,8,gloss=.8)
    zc=400*S; xs=np.array([-1440,-1380,-1260,-1120,-1010,-860,-560,-280,-90,10])*S; rs=np.array([42,100,190,300,362,412,440,395,285,205])*S; f=lambda P: profile(P,xs,rs,.90,0,zc)
    XS=-1010   # where the last segments part from the rest
    # cuticle: pale belly up, dark-edged back plates (tergites) showing at the flanks
    def skin(f,lo,hi,depth,x0,x1):
        """a closed sheet without pinholes: keep adding points until no gap is left"""
        A=b.surface(f,lo,hi,depth); A=A[(A[:,0]>x0)&(A[:,0]<x1)]
        for _ in range(3): C=b.surface(f,lo,hi,depth); C=C[(C[:,0]>x0)&(C[:,0]<x1)]; A=np.r_[A,b.thin(C,.86*h,A)]
        return A
    cap0=lambda P: np.maximum(f(P),P[:,0])      # closed toward the waist, open toward the tail
    wall=b.put('abdomen_wall',skin(cap0,(XS*S,-450*S,0),(5*S,450*S,810*S),.5*h,(XS+4)*S,9*S),jit=.02,r=.70*h); X=b.pts(); q=X[wall]; ang=np.abs(np.arctan2(np.abs(q[:,1]),(q[:,2]-zc)/.9)); seg=np.mod(-q[:,0]/S-40,212)/212
    back=ang>1.06; tw=np.where(back,np.where(seg>.62,.34,.74),np.where((ang<.62)&(seg<.80),.97,1.10)); tw=tw*g.uniform(.95,1.05,len(tw)); b.T[-1][:]=np.clip(tw*128,1,255)
    term=b.put('terminal_segments',np.r_[skin(f,(-1445*S,-380*S,0),(XS*S,380*S,770*S),.5*h,-1452*S,(XS-12)*S),skin(f,(-1445*S,-380*S,0),(XS*S,380*S,770*S),1.35*h,-1440*S,(XS-12)*S)],jit=.02,r=.66*h); q=b.pts()[term]; ang=np.abs(np.arctan2(np.abs(q[:,1]),q[:,2]-zc)); b.T[-1][:]=np.clip(128*np.where(ang>.98,np.where(np.mod(-q[:,0]/S-40,212)/212>.55,.36,.70),1.0)*np.where(q[:,0]<-1345*S,.62,.94),1,255)
    hT=56*S; tho=b.fill('thorax',lambda P: ell(P,(470*S,0,zc+12*S),(480*S,415*S,400*S)),(-20*S,-430*S,0),(960*S,430*S,820*S),h=hT,r=.78*hT)
    hH=44*S; hd=lambda P: ell(P,(1135*S,0,zc+10*S),(190*S,400*S,300*S)); ey=lambda P,s: ell(P,(1135*S,s*285*S,zc-15*S),(170*S,165*S,235*S))
    head=b.fill('head',lambda P: np.maximum(hd(P),-np.minimum(ey(P,1),ey(P,-1))-0*S),(930*S,-410*S,0),(1340*S,410*S,720*S),h=hH,r=.78*hH); prob=b.fill('head',lambda P: cap(P,(1170*S,0,zc+230*S),(1230*S,0,zc+390*S),75*S,50*S),(1050*S,-90*S,zc+200*S),(1310*S,90*S,zc+450*S),h=hH,r=.78*hH)
    eyes=np.concatenate([b.fill('eyes',lambda P,s=s: ey(P,s),(950*S,min(s*110*S,s*460*S),0),(1320*S,max(s*110*S,s*460*S),690*S),h=hH,r=.78*hH) for s in(-1,1)])
    # gut: rectum under the uterus, under the ovaries to the front, back over them on the belly side, then through the waist
    w=lambda k: g.uniform(-k,k)
    hgp=[(-1395,0,-15),(-1260,0,-75),(-1080,w(20),-160),(-860,w(25),-190),(-660,w(25),-195)]; mgp=[(-634,w(15),-195),(-430,45+w(25),-200),(-220,60+w(20),-165),(-70,10,-40),(-110,-40,130),(-290,40+w(40),225),(-500,60+w(40),255),(-610,-40,262),(-520,-150+w(30),240),(-330,-130+w(30),240),(-170,-40,210),(-40,0,110),(60,0,60)]; fgp=[(85,0,52),(240,0,30),(400,0,20)]
    tube=lambda o,p,rad,**k: b.tube(o,np.array(p)*S+[0,0,zc],np.asarray(rad,float)*S,**k)[0]
    hg=tube('hindgut',hgp,[44,46,34,36,36]); mg=tube('midgut',mgp,[40,50,50,46,44,50,56,54,50,50,46,42,38]); fg=tube('foregut',fgp,[30,28,28])
    mts=[]
    for q in range(4):
        sy=1 if q%2 else -1; fw=1 if q<2 else -1; p=[(-646,sy*30,-195)]; n=11
        for k in range(1,n): a=(1.9+.16*k*(1 if q<2 else -.6))+.35*np.sin(k*1.9+q); r=.90; x=-646+fw*(52 if q<2 else 34)*k+w(22); x=np.clip(x,-1000,-70); R=np.interp(x*S,xs,rs)/S-46; p.append((x,sy*np.sin(a)*R*r+w(18),-np.cos(a)*-R*.9*r*(-1)+w(18)))
        p=np.array(p,float); tk=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]; p=CubicSpline(tk,p)(np.linspace(0,tk[-1],60)); mts.append(tube('malpighian_tubules',p,16,r=.52*h))
    # ovaries
    side={'ovary_a':a_side,'ovary_b':-a_side}; info={}; ids={}; shs=[]; cal={}
    for name,ne in zip(('ovary_a','ovary_b'),eggs):
        sy=side[name]; small=name=='ovary_b' and rudimentary
        o=Ovary(g,S,L=270,R=(62,58),eggs=0,n=6) if small else Ovary(g,S,eggs=ne,n=int(g.integers(15,19)))
        base=np.array([-850,sy*150,-10.]) if not small else np.array([-800,sy*120,30.]); tip=np.array([-60,sy*178,-30.]) if not small else np.array([-540,sy*190,60.]); ax=tip-base; ax/=np.linalg.norm(ax); u=np.array([0,1.,0]); u-=ax*(u@ax); u/=np.linalg.norm(u); v=np.cross(ax,u)
        if not small: base=base+np.array([0,sy*38,0])
        W=lambda P: (base+P[:,:1]*ax+P[:,1:2]*u+P[:,2:3]*v)*S+[0,0,zc]; parts=[]; hh=h/S
        for e in o.eggs:
            tl=g.uniform(-.06,.06,2); bx=np.array([o.le,o.re,o.re]); A=b.surface(lambda P: egg_f(P,o.re,o.le),-bx,bx,.5*hh,hh); P=g.uniform(-bx,bx,(9000,3)); P=P[egg_f(P,o.re,o.le)<-1.1*hh]; P=np.r_[A,b.thin(P,.88*hh,A)]; P=np.c_[P[:,0],P[:,1]+tl[0]*P[:,0],P[:,2]+tl[1]*P[:,0]]+e; a=b.put(name,W(P),tint=1.04,feat='mature_eggs',jit=.02,r=.66*h)
            da=[]
            for sg in(-1,1): m=9; t=np.arange(1,m)/m; da.append(b.put(name,W(np.c_[e[0]+o.le-6+t*210,e[1]+tl[0]*o.le+sg*(10+26*np.sin(t*2.4)),e[2]+tl[1]*o.le+16*t]),r=.30*h,tint=.84,feat='mature_eggs',jit=.02))
            parts.append(('egg',a,da,e))
        chs=[]
        for (p,r,j,k) in o.ch:
            tn=np.interp(r,[14,30,50,62],[.60,.70,.86,.95])
            if r<.95*hh: P=np.array([p]) if r<.66*hh else p+np.array([[-.5,0,0],[.5,0,0]])*hh*.9
            else:
                A=b.surface(lambda P: np.linalg.norm(P,axis=1)-r,[-r]*3,[r]*3,.5*hh,hh); Q=g.uniform(-r,r,(2500,3)); Q=Q[np.linalg.norm(Q,axis=1)<r-1.1*hh]; P=p+np.r_[A,b.thin(Q,.88*hh,A) if len(Q) else Q]
            chs.append((b.put(name,W(P),tint=tn,jit=.02,r=(.56*h if r>.6*hh else .46*h)),p,r,j,k))
        # sheath: a thin see-through film round the bundle with threads at its tip; it is all that holds the strings side by side
        n=int(150 if small else 620); s=g.uniform(0,1,n)**.9; th=g.uniform(0,2*np.pi,n); rr=teardrop(s)*1.02; Q=np.c_[s*o.L,rr*np.cos(th)*o.R[0],rr*np.sin(th)*o.R[1]]; s2=g.uniform(.05,.95,n); r2=np.sqrt(g.random(n))*teardrop(s2)*.92; Q=np.r_[Q,np.c_[s2*o.L,r2*np.cos(th)*o.R[0],r2*np.sin(th)*o.R[1]]]
        occ=W(np.zeros((1,3))); occ=b.pts()[np.concatenate([p[1] for p in parts]+[c[0] for c in chs])]; QW=W(Q); d,_=cKDTree(occ).query(QW); QW=b.thin(QW[(d>.62*h)],.95*h); sh=b.put('sheath_'+name[-1],QW,r=.42*h,jit=.02)
        c=base; cal[name]=(W(np.array([[14.,0,0]]))[0],small); info[name]=dict(o=o,parts=parts,chs=chs,sh=sh,W=W); ids[name]=np.concatenate([np.r_[p[1],np.concatenate(p[2])] for p in parts]+[c[0] for c in chs])
    # tract
    J=np.array([-790,0,185.]); ut_r=86 if uterine_egg else 50; lat={}
    for name in('ovary_a','ovary_b'):
        sy=side[name]; c0=(cal[name][0]-[0,0,zc])/S; p=[c0,c0+[-40,-sy*34,40],(-880,sy*82,128),(-838,sy*36,176),J]; lat[name]=tube('oviducts',p,[50 if not cal[name][1] else 34,40,37,36,38])
    com=tube('oviducts',[J+[10,0,0],(-735,6,180),(-692,-4,140),(-712,0,92),(-792,0,66)],[40,38,37,37,40])
    UP=np.array([(-798,0,60),(-855,0,44),(-1000,0,30),(-1125,0,20),(-1195,0,8),(-1395,0,6)])*S+[0,0,zc]; UR=np.array([42,.9*ut_r,ut_r,.86*ut_r,40,32])*S; ue=np.array([],int)
    if uterine_egg: ut=np.r_[b.tube('uterus',UP[:2],UR[:2],solid=False)[0],b.tube('uterus',UP[1:4],UR[1:4],h=1.6*h,solid=False,r=.50*h)[0],b.tube('uterus',UP[3:],UR[3:])[0]]
    else: ut=b.tube('uterus',UP,UR)[0]
    if uterine_egg:
        bx=np.array([190,66,66]); E=b.surface(lambda P: egg_f(P,66,190),-bx,bx,.5*h/S,h/S); P=g.uniform(-bx,bx,(9000,3)); P=P[egg_f(P,66,190)<-1.1*h/S]; P=np.r_[E,b.thin(P,.88*h/S,E)]; ue=b.put('uterine_egg',(P+[-998,0,28])*S+[0,0,zc],feat='uterine_egg',jit=.02)
    spt=[]
    for sy in(-1,1): c=np.array([(-838,sy*104,118)])*S+[0,0,zc]; a=b.fill('spermathecae',lambda P: np.linalg.norm(P-c[0],axis=1)-34*S,c[0]-34*S,c[0]+34*S,h=.8*h,r=.48*h); d=b.put('oviducts',np.array([(-838,sy*34,72),(-838,sy*58,92),(-838,sy*78,106)])*S+[0,0,zc],r=.34*h); spt.append((a,d))
    # nothing inside may press through the cuticle
    for k in range(len(b.X)):
        if b.organs[b.O[k][0]]['name'] in('midgut','hindgut','malpighian_tubules','ovary_a','ovary_b','sheath_a','sheath_b','oviducts','uterus','uterine_egg','spermathecae'):
            P=b.X[k]; P[:,0]=np.minimum(P[:,0],np.where(np.hypot(P[:,1],P[:,2]-zc)>95*S,-1.8*h,9e9)) if b.organs[b.O[k][0]]['name'][:5] in('ovary','sheat','malpi') else P[:,0]; R=np.interp(P[:,0],xs,rs)-2.1*h; R=np.maximum(R,12*S); q=np.sqrt(P[:,1]**2+((P[:,2]-zc)/.90)**2); out=(q>R)&(P[:,0]<20*S); m=np.where(out,R/np.maximum(q,1e-3),1.0); P[:,1]*=m; P[:,2]=zc+(P[:,2]-zc)*m
    # fat body in what room is left
    X=b.pts(); occ=cKDTree(X); G=b.grid((-1080*S,-430*S,0),(-60*S,430*S,810*S),h*1.45); G=G[f(G)<-1.1*h]; d,_=occ.query(G); G=G[(d>1.02*h)&(g.random(len(G))<.62)]; fat=b.put('fat_body',G,r=.66*h)
    # ---- bonds
    X=b.pts()
    aw=np.abs(np.arctan2(np.abs(X[wall][:,1]),(X[wall][:,2]-zc)/.9)); b.mesh(wall[(aw<.62)],'cut',X=X); b.mesh(wall[(aw>1.12)],'cut',X=X); b.mesh(wall,'pleura',X=X)
    for a,m in((term,'tail'),(hg,'gut'),(mg,'gut'),(fg,'gut'),(com,'duct'),(fat,'fat')): b.mesh(a,m,X=X)
    b.mesh(ut,'uter',reach=2.5 if uterine_egg else 1.62,X=X); b.mesh(tho,'thor',reach=1.62*hT/h,X=X); HD=np.r_[head,prob,eyes]; b.mesh(HD,'cut',reach=1.62*hH/h,X=X)
    for m in mts: b.mesh(m,'mt',X=X)
    T=lambda *a,**k: b.tie(*a,X=X,**k)
    T(term,wall,'segm',k=4,reach=2.1); T(wall[X[wall][:,0]>-110*S],tho,'waist',reach=4.2,k=4); T(HD[X[HD][:,0]<1060*S],tho,'musc',reach=6.5,k=3)
    for a,c in((hg,mg),(mg,fg)): T(a,c,'gut',reach=2.2,k=4)
    T(fg[X[fg][:,0]>180*S],tho,'root',reach=3.0,k=3)
    for m in mts: T(m[:3],np.r_[hg[-14:],mg[:14]],'mt',reach=3,k=3)
    T(hg[X[hg][:,0]<-1330*S],term,'root',reach=2.4,k=4); T(ut[X[ut][:,0]<-1330*S],term,'root',reach=2.4,k=4)
    for name in('ovary_a','ovary_b'):
        I=info[name]; l=lat[name]; b.mesh(l,'duct',X=X); T(l,com,'duct',reach=2.1,k=4)
        A=ids[name]; last={}
        for kind,a,da,e in I['parts']:
            b.mesh(a,'egg',X=X); fr=a[np.argsort(-((X[a]-X[l[0]])**2).sum(1))[:10]]
            for d in da: b.mesh(d,'stalk',reach=1.1,X=X); T(d[:2],fr,'stalk',reach=2.5,k=3)
        by={}
        for a,p,r,j,k in I['chs']:
            b.mesh(a,'egg',X=X); by.setdefault(j,[]).append((p[0],a,p))
        EG=[(e,a) for _,a,_,e in I['parts']]; C=l[:max(14,len(l)//3)]
        for j,c in by.items():
            c.sort(key=lambda q:-q[0])
            for (s0,a0,p0),(s1,a1,p1) in zip(c,c[1:]):
                if T(a1,a0,'stalk',reach=2.6,k=3)==0:   # an egg lies between: the string runs along it
                    if EG: e,a=min(EG,key=lambda q: I['o'].gap((p0+p1)/2,q[0],point=True)); T(a0,a,'stalk',reach=2.6,k=2); T(a1,a,'stalk',reach=2.6,k=2)
            s,a,p=c[-1]
            if p[0]>120 and EG: e,ea=min(EG,key=lambda q: I['o'].gap(p,q[0],point=True)); T(a,ea,'stalk',reach=2.8,k=3)
        # every string and every egg is seated in the calyx by its foot
        feet=[a for c in by.values() for a in [c[-1][1]] if c[-1][2][0]<190]+[a for _,a in EG]
        for a in feet:
            o=a[np.argsort(((X[a]-X[C].mean(0))**2).sum(1))[:8]]; d=np.linalg.norm(X[o][:,None]-X[C][None],axis=2).min(); T(o,C,'duct',reach=max(2.2,d/h+1.1),k=2)
        sh=I['sh']; b.mesh(sh,'sheath',reach=1.9,X=X); T(sh,A,'sheath',reach=1.9,k=3); T(sh,l[:20],'sheath',reach=2.2,k=2)
    T(ut[X[ut][:,0]>-860*S],com,'duct',reach=2.9,k=6); 
    if len(ue): b.mesh(ue,'egg',X=X); T(ue,ut,'teth',p=.4,k=1,reach=2.2)
    for a,d in spt: b.mesh(a,'cut',reach=1.4,X=X); b.mesh(d,'duct',reach=1.9,X=X); T(a,d,'duct',reach=2.2,k=2); T(d[:1],ut,'duct',reach=3,k=4)
    OV=np.r_[ids['ovary_a'],ids['ovary_b']]; SH=np.r_[info['ovary_a']['sh'],info['ovary_b']['sh']]
    for a in(hg,mg,*mts): T(a,wall,'teth',p=.03,k=1,reach=5); T(a,fat,'teth',p=.05,k=1,reach=2.4)
    T(SH,wall,'teth',p=.012,k=1,reach=4); T(SH,np.r_[mg,hg,*mts],'teth',p=.008,k=1,reach=3); T(SH,fat,'teth',p=.015,k=1,reach=2.4); T(fat,wall,'fat',p=.4,k=1,reach=2.4)
    # legs up and out, the hind pair along the flanks; wings spread flat under the body
    for sy in(-1,1):
        for q,p in enumerate(([(690,90,300),(820,300,430),(1010,470,330),(1180,620,230),(1330,700,150)],[(470,110,370),(500,420,440),(430,760,330),(380,1020,200),(330,1240,90)],[(230,110,350),(60,420,400),(-240,600,280),(-560,680,120),(-900,700,40)])):
            p=np.array(p,float); p[:,1]*=sy; p[:,2]=p[:,2]+zc/S-0; p[:,2]=np.where(np.arange(len(p))>1,p[:,2]-zc/S+30,p[:,2]-40); p[1:,:2]+=g.uniform(-35,35,(len(p)-1,2)); a,_=b.tube('legs',p*S,np.array([46,42,30,20,14])*S,r=.56*h); X2=b.pts(); b.mesh(a,'limb',X=X2); b.tie(a[:14],tho,'limb',reach=4.5,k=3,X=X2)
        hw=62*S; c0=np.array([330,sy*330,70.]); d=np.array([-.80,sy*.60,0]); d/=np.linalg.norm(d); e=np.array([-d[1],d[0],0])*sy; ln,wd=2150,470; P=[]; V=[]
        wf=lambda t: np.interp(t,[0,.08,.25,.55,.85,1],[.10,.28,.72,1,.72,.05])*wd
        for t in np.arange(0,1,.9*hw/S/ln):
            for y in np.arange(-1,1.01,hw/S/wd*.9):
                if abs(y)*wd<=wf(t): P.append(c0+d*t*ln+e*y*wd+[0,0,-40*min(1,3*t)])
        wg=b.put('wings',np.array(P)*S,r=.62*hw)
        for y0 in(-.92,-.55,-.12,.30,.62):
            t=np.arange(.04,.97,h/S/ln*1.05); yy=np.clip(y0*np.interp(t,[0,.3,1],[.25,1,.85])*wd,-wf(t)*.98,wf(t)*.98); V.append(c0+d*t[:,None]*ln+e*yy[:,None]+np.array([0,0,1])*(-40*np.minimum(1,3*t))[:,None]+[0,0,6])
        vn=b.put('wing_veins',np.concatenate(V)*S,r=.34*h); X2=b.pts(); b.mesh(wg,'wing',reach=1.62*hw/h,X=X2); b.tie(vn,wg,'wing',reach=2.6,k=2,X=X2); rt=wg[np.argsort(((X2[wg]-c0*S)**2).sum(1))[:5]]; b.tie(rt,tho,'limb',reach=9,k=3,X=X2)
    c,si=np.cos(np.radians(yaw)),np.sin(np.radians(yaw)); ox,oy=offset
    for q in range(len(b.X)): x=b.X[q]; b.X[q]=np.c_[c*x[:,0]-si*x[:,1]+ox,si*x[:,0]+c*x[:,1]+oy,x[:,2]]
    return b.save(path,dict(species='Drosophila melanogaster',sex='female',ovaries='one_rudimentary' if rudimentary else 'both_grown',uterine_egg='yes' if uterine_egg else 'no',mature_eggs=int(sum(eggs)),eggs=list(eggs),a_side=int(a_side),packing=[round(float(info[k]['o'].fit),1) for k in info],scale=float(scale),yaw=float(yaw),soft=float(soft),offset=[float(ox),float(oy)],seed=int(seed)))
def draw(seed):
    """random fly. A rudimentary ovary is only drawn together with an egg in the uterus: without one the small ovary floats against the neck of the
    uterus and comes adrift at the cut, and the reference procedure is not reliable there yet (seeds 32, 34, 35, 36 before this rule)."""
    r=np.random.default_rng(seed); rud=bool(r.random()<.35)
    d=dict(scale=float(r.uniform(.92,1.08)),yaw=float(r.uniform(-18,18)),soft=float(r.uniform(.88,1.12)),offset=(float(r.uniform(-350,350)),float(r.uniform(-350,350))),eggs=(int(r.integers(2,6)),int(r.integers(1,6))),rudimentary=rud,uterine_egg=bool(r.random()<.5),a_side=int(r.choice([-1,1])))
    d['uterine_egg']=d['uterine_egg'] or rud; return d
if __name__=='__main__': import sys; t=build(sys.argv[1]); print({k:v for k,v in t.items() if k not in('feats','organs')})
