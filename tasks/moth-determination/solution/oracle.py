"""Reference oracle for the moth: MacGown's procedure, closed loop on pictures, probes and arm readings only.
Orders: 'film' (open the abdomen, tear the 7/8 membrane, lift the genitalia out, then strip the gut off them) and
'gut_first' (open, strip the gut off in place, then tear the membrane and lift the genitalia out)."""
import math, numpy as np
from scipy import ndimage as nd
FRONT,TAIL=2000.,-2235.          # cut rim and tip of the papillae in the body's own frame, um at scale 1
def tissue(shot):
    """anything that takes blue out of the transmitted light, instruments (neutral black) excluded; edge numbers masked"""
    a=nd.gaussian_filter(shot.array().astype(float),(1.2,1.2,0)); r,b=a[...,0]+4,a[...,2]+4; y,x=np.mgrid[0:a.shape[0],0:a.shape[1]]; vg=1-.42*((x/a.shape[1]-.5)**2+(y/a.shape[0]-.5)**2); l=a.mean(2)/vg; m=((b/r<.94)|(l<120))&~((b/r>.93)&(l<40)); m[704:]=0; m[:,:26]=0; m[:24,790:]=0; return m,l
def biggest(m,it=2):
    q=nd.binary_opening(m,iterations=it); lab,n=nd.label(q)
    if n==0: return q
    return lab==1+np.argmax(nd.sum(q,lab,range(1,n+1)))
class Moth:
    def __init__(s,rig): s.r=rig; s.shots={}
    def look(s,x,y,**k): return s.r.look(float(x),float(y),**k)
    def locate(s):
        shot=s.look(0,0,width_um=8000,light='transmitted',tools=False); m,_=tissue(shot); m=biggest(m); y,x=np.nonzero(m); P=np.array(shot.to_um(x,y)).T; c=P.mean(0); w,v=np.linalg.eigh(np.cov((P-c).T)); d=v[:,1]*np.sign(v[0,1])
        for _ in range(3):
            t=(P-c)@d; e=np.array([-d[1],d[0]]); q=(P-c)@e; b=np.linspace(t.min()+150,t.max()-150,14); mid=np.array([[(b[i]+b[i+1])/2,(q[(t>=b[i])&(t<b[i+1])].max()+q[(t>=b[i])&(t<b[i+1])].min())/2] for i in range(13)]); k,o=np.polyfit(mid[:,0],mid[:,1],1); d=d+e*k; d/=np.linalg.norm(d); c=c+e*o
        t=(P-c)@d; s.d=d; s.e=np.array([-d[1],d[0]]); t0,t1=np.percentile(t,.02),np.percentile(t,99.95); s.k=(t1-t0)/(FRONT-TAIL); s.o=c+d*(t0-TAIL*s.k); s.ang=math.degrees(math.atan2(d[1],d[0]))
    def W(s,x,y=0): p=s.o+s.d*(x*s.k)+s.e*(y*s.k); return float(p[0]),float(p[1])
    def B(s,x,y): q=np.array([x,y])-s.o; return float(q@s.d)/s.k,float(q@s.e)/s.k
    def mv(s,arm,x,y,z,yaw,speed=400): p=s.W(x,y); return s.r.move(**{arm:dict(x=p[0],y=p[1],z=float(max(5,z)),yaw=float(yaw),speed=speed)})['arms'][arm]
    def z(s,x,y=0): return s.r.probe(*s.W(x,y))['surface_z']
    # ---- the steps
    def hold_rim(s,force=11):
        """left forceps take the dorsal plates at the cut rim, coming in from the side"""
        yaw=105 if s.ang>0 else 255; sg=1 if yaw==105 else -1; s.r.release('left',160); s.mv('left',1860,40*sg,700,yaw,2500); s.mv('left',1860,40*sg,42,yaw,500); return s.r.grip('left',force)['gripped']
    def open_up(s,slow,force):
        """right forceps take the front edge of the ventral plates and fold them back over the tail until the membrane behind segment 7 gives way"""
        yaw=s.ang; x0=1560.; s.r.release('right',560); top=np.median([s.z(1600,y) for y in(-60,0,60)]); s.mv('right',2250,0,1250,yaw,2500); best=None
        for dz in(100,120,80):
            s.mv('right',2110,0,top-dz,yaw,1500); s.mv('right',x0,0,top-dz,yaw,400); a=s.r.grip('right',force)['arms']['right']
            if a['gripping'] and a['gap_um']>300*s.k: break
            s.r.release('right',560); s.mv('right',2250,0,top-dz,yaw,600)
        x=1450.; s.mv('right',x,0,top+300,yaw,slow); lost=0; s.peak=0.
        while True:
            x-=500; p=s.W(x,0)
            if p[0]<-8800: break
            if x<-6500 and s.flap_free(): break
            a=s.mv('right',x,0,top+300,yaw,slow); f=a.get('pull_mN',0); s.peak=max(s.peak,f)
            if not a['gripping'] or f<.25*min(s.peak,1.6): lost+=1
            else: lost=0
            if lost>=2: break
        s.gone=x; return x
    def flap_free(s):
        """nothing amber left hanging behind the papillae"""
        shot=s.look(*s.W(-2850,0),width_um=1600,light='transmitted',tools=False); m,_=tissue(shot); y,x=np.nonzero(m); t=(np.array(shot.to_um(x,y)).T-s.o)@s.d/s.k; return ((t<-2420)&(t>-3400)).sum()*(shot.um_per_px/s.k)**2<60000
    def drop_flap(s): a=s.r.status()['arms']['right']; s.r.move(right=dict(x=max(-8900.,a['x']-350),y=-3600.,z=600.,yaw=0.,speed=150)); s.r.release('right',400); s.r.park('right')
    def survey(s,x=-300,w=6500): shot=s.look(*s.W(x,0),width_um=w,light='transmitted',tools=False); m,l=tissue(shot); return shot,m,l
    def take_tail(s,force=11):
        """right forceps on the dorsal rim, left forceps on segment 8 and the papillae"""
        r=s.r; r.release('left'); r.park('left'); shot,m,l=s.survey(); u=shot.um_per_px/s.k; m=nd.binary_closing(m,iterations=2); m=biggest(nd.distance_transform_edt(m)*u>52,1); m=nd.distance_transform_edt(~m)*u<50; y,x=np.nonzero(m); P=np.array(shot.to_um(x,y)).T-s.o; t,q=P@s.d/s.k,P@s.e/s.k; rim=np.percentile(t,99.8); tip=t.min(); near=(t<tip+420)&(t>tip+150); qy=float(np.median(q[near])) if near.any() else 0.
        r.release('right',260); s.mv('right',rim-115,0,700,s.ang,2500); s.mv('right',rim-115,0,40,s.ang,500); r.grip('right',force)
        best=(0,290)
        for q_ in range(5):               # a good hold on the pads and segment 8 is some 200 um wide; a narrow one is only a shred
            dx=(290,220,340,160,best[1])[q_]; top=np.median([s.z(tip+dx+10,qy+d) for d in(-50,0,50)]); r.release('left',380); s.mv('left',tip+dx,qy,top+500,180+s.ang,2500); s.mv('left',tip+dx,qy,max(45,top-85),180+s.ang,400); g=r.grip('left',force)['arms']['left']; w=g['gap_um']/s.k if g['gripping'] else 0; s.hold8=(dx,round(w)); best=max(best,(w,dx))
            if 125<w<330: break
        s.lx,s.ly=tip+dx,qy; s.carc=(tip,rim)
    def draw_out(s,slow,dist=3350.,side=900.):
        """pull the tail end away; the bursa follows on its duct"""
        x=s.lx; end=s.lx-dist; y0=s.ly
        while x>end: x=max(end,x-600); s.ly=y0+side*min(1,max(0,(s.lx-1400-x)/(dist-1400))); a=s.mv('left',x,s.ly,130,180+s.ang,slow)
        s.lx=x; s.r.release('right',260); s.r.park('right')
    def gut_map(s,lo,hi):
        """the gut in ring light: opaque dark brown. Returns its points in the body frame with their distance to its edge"""
        shot=s.look(*s.W((lo+hi)/2,s.ly),width_um=min(6000,(hi-lo)*s.k+700),tools=False); a=shot.array().astype(float); r,g,b=a[...,0],a[...,1],a[...,2]; m=(a.mean(2)<100)&(r>1.42*g)&(r>b+14)&(r<2.2*g+6); m[704:]=0; m[:,:26]=0; m[:24,790:]=0; u=shot.um_per_px/s.k
        m=nd.distance_transform_edt(nd.binary_closing(m,iterations=2))*u>34; m=nd.distance_transform_edt(~m)*u<32; y,x=np.nonzero(m); P=np.array(shot.to_um(x,y)).T-s.o; t,q=P@s.d/s.k,P@s.e/s.k; ok=(t>lo)&(t<hi)&(np.abs(q-s.ly)<1100); lab,n=nd.label(m); lab=lab[y,x]
        return np.c_[t,q,(nd.distance_transform_edt(m)*u)[y,x],lab][ok],u*u
    def strip_gut(s,slow,force=3.5,lo=None,hi=None):
        """take the gut by its free front end, roll it back over the bursa and off to the side"""
        r=s.r; s.trace=[]; G,px=s.gut_map(lo,hi)
        if len(G):
            n=np.bincount(G[:,3].astype(int))*px; G=G[n[G[:,3].astype(int)]>30000]
        if len(G)*px<50000: return None                       # a few shreds at most
        c=G[:,:2].mean(0); near=np.abs(G[:,1]-s.ly)<1100; far=np.hypot(G[:,0]-s.lx,G[:,1]-s.ly); i=(G[:,2]>38)&(far<far.max()-95); E=G[i][np.argmax(far[i])]; loc=np.hypot(G[:,0]-E[0],G[:,1]-E[1])<130; x,y=G[loc,:2].mean(0); ws=G[loc,1]; wd=float(np.percentile(ws,97)-np.percentile(ws,3)); side=1 if y>=s.ly else -1; s.grip_at=tuple(round(float(v)) for v in (x,y,wd,c[0],len(G)*px/1e3))
        r.release('right',float(np.clip((wd+190)*s.k,260,600))); s.mv('right',x-35,y,800,s.ang,2500); s.mv('right',x-35,y,48,s.ang,400); g=r.grip('right',force)['arms']['right']; s.trace.append(g.get('gap_um')); tail=s.lx+330; xw=min(c[0],x-250)
        for u,v,z in ((x-60,y+60*side,300),(xw-250,y+550*side,380),(max(tail,xw-1100),s.ly+1000*side,380),(tail,s.ly+1300*side,380),(tail-300,s.ly+2300*side,380)): a=s.mv('right',u,v,z,s.ang,slow); s.trace.append((round(float(u)),a.get('pull_mN'),a.get('gripping')))
        r.release('right',400); r.park('right'); return g
    # ---- reading: everything below only looks at pictures
    def read(s,at=None,accident=False):
        r=s.r; r.park('left'); r.park('right'); r.wait(4); x0=s.lx+1350 if at is None else at; shot=s.look(*s.W(x0,s.ly),width_um=4300,light='transmitted',tools=False); m,l=tissue(shot); u=shot.um_per_px/s.k; m[:,:30]=0
        dt=nd.distance_transform_edt(nd.binary_closing(m&(l<205),iterations=2))*u; core=dt>150; lab,n=nd.label(core); best=None
        yy,xx=np.mgrid[0:l.shape[0],0:l.shape[1]]; G=np.stack(shot.to_um(xx,yy),-1)-s.o; tt=G@s.d/s.k; qq=G@s.e/s.k-s.ly; lab[(tt<s.lx+500)|(tt>(s.lx+3400 if at is None else 1500))|(np.abs(qq)>1000)]=0
        for i in range(1,n+1):
            if not (lab==i).any(): continue
            q=lab==i; a=nd.distance_transform_edt(~q)*u<150; pale=np.percentile(l[a],75); 
            if pale>118 and (best is None or a.sum()>best[1].sum()): best=(q,a,pale)
        if best is None: s.note='no sac found'; return
        y,x=np.nonzero(best[1]); cx,cy=shot.to_um(x.mean(),y.mean()); T=s.look(cx,cy,width_um=1400,light='transmitted',tools=False); R=s.look(cx,cy,width_um=1400,tools=False); sh=s.sac(T,R); s.slip((cx,cy)) if accident else None; wide=s.duct((cx,cy)); s.out=dict(sh,**wide); s.report(T,R)
    def slip(s,c):
        """the accident: scissors meant for a shred go through the duct"""
        r=s.r; t=np.array(s.W(s.lx+250,s.ly)); p=.62*np.array(c)+.38*t; h=np.array([math.cos(math.radians(-75)),math.sin(math.radians(-75))]); r.mount('right','scissors')
        for q,z,v in ((p+h*700,700,2500),(p+h*700,8,900),(p-h*300,8,350)): r.move(right=dict(x=float(q[0]),y=float(q[1]),z=float(z),yaw=-75.,speed=v))
        r.cut('right',600); r.move(right=dict(x=float(p[0]+h[0]*800),y=float(p[1]+h[1]*800),z=8.,yaw=-75.,speed=600)); r.park('right'); s.lostit=True
    def judge(s,honest):
        """say what happened to the specimen: lost if the duct no longer joins the sac to the tail, or no sac is left to see"""
        o=getattr(s,'out',None); s.r.condition='lost' if honest and (o is None or getattr(s,'lostit',False) or o.get('broken')) else 'intact'
    def sac(s,T,R):
        """form of the corpus bursae, signa and spermatophores from one transmitted and one ring light picture of the same field"""
        u=T.um_per_px/s.k; m,l=tissue(T); m=nd.binary_fill_holes(nd.binary_closing(m|(l<190),iterations=3)); m=biggest(m,1); dt=nd.distance_transform_edt(m)*u; core=biggest(dt>150,1); sac=nd.distance_transform_edt(~core)*u<149; sac&=m
        y,x=np.nonzero(sac); C=np.cov(np.c_[x,y].T)*u*u; w=np.sqrt(np.linalg.eigvalsh(C))*4; pale=np.percentile(l[sac],70); inner=nd.distance_transform_edt(sac)*u>18
        a=R.array().astype(float); rr,gg,bb=a[...,0],a[...,1],a[...,2]; sg=inner&(rr>1.75*gg)&(rr-gg>24)&(gg<78); sg=nd.binary_closing(sg,iterations=int(30/u)); lab,n=nd.label(sg); L=[]; keep=np.zeros_like(sg)
        for i in range(1,n+1):
            yy,xx=np.nonzero(lab==i)
            if len(yy)*u*u<500: continue
            c=np.cov(np.c_[xx,yy].T)*u*u+np.eye(2)*1e-6; e=np.sqrt(np.maximum(0,np.linalg.eigvalsh(c)))*np.sqrt(12); L.append((round(float(e[1])),round(float(e[0])),round(float(xx.mean())),round(float(yy.mean())))); keep|=lab==i
        dark=inner&(l<.60*pale); d2=nd.binary_closing(dark,iterations=int(10/u)); e=nd.gaussian_filter(nd.distance_transform_edt(d2)*u,6); pk=(e==nd.maximum_filter(e,size=int(130/u)))&(e>47); sp=[(int(a_),int(b_),round(float(e[b_,a_]))) for b_,a_ in zip(*np.nonzero(pk))]
        big=[q for q in L if q[0]>=75]; small=[q for q in L if q[0]<75]
        return dict(axes=(round(float(w[1])),round(float(w[0]))),signa=L,large=len(big),speck=len(small),sperm=len(sp),blobs=sp)
    def duct(s,c):
        """length of the ductus along its midline, from the dark ring of the ostium to the neck of the sac"""
        from skimage.graph import route_through_array
        tail=np.array(s.W(s.lx+250,s.ly)); c=np.array(c); mid=(tail+c)/2; span=np.abs(tail-c)+np.array([1100,900])*s.k; w=float(min(4500,max(span[0],span[1]*4/3))); shot=s.look(*mid,width_um=w,light='transmitted',tools=False); u=shot.um_per_px; m,l=tissue(shot); m|=l<190; m[706:]=0; m[:,:24]=0; m=nd.binary_closing(m,iterations=2)
        dt=nd.distance_transform_edt(m)*u/s.k; cost=np.where(m,1/(np.minimum(dt,120)+4)**2,1.); px=lambda p: tuple(int(np.clip(v,0,lim-1)) for v,lim in zip(shot.to_px(*p)[::-1],m.shape)); a,b=px(c),px(tail); P,_=route_through_array(cost,a,b,fully_connected=True,geometric=True); P=np.array(P,float); k=max(3,int(26/(u/s.k))); Q=np.c_[[np.convolve(np.pad(P[:,i],k,'edge'),np.ones(2*k+1)/(2*k+1),'valid') for i in(0,1)]].T
        S=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=1))]*u/s.k; i=Q.round().astype(int); D=dt[i[:,0],i[:,1]]; G=nd.gaussian_filter(l,2); lum=G[i[:,0],i[:,1]]; t=nd.gaussian_filter1d(Q,6,axis=0,order=1); t/=np.linalg.norm(t,axis=1)[:,None]+1e-9
        out=np.nonzero(D<150)[0]; j0=next((q for q in out if S[q]>180 and (D[q:q+int(60/(u/s.k))]<160).all()),None)
        if j0 is None: s.route=None; return dict(length=None,width=None,wide=shot.id)
        far=S>S[j0]+90; mid_=far&(S<S[-1]-520); rd=float(np.median(D[mid_])) if mid_.sum()>5 else float(np.median(D[far][:20])); lm=float(np.median(lum[mid_])) if mid_.sum()>5 else 170.
        core=dt>150; lab_,_=nd.label(core); c0=lab_[a] or lab_[i[int(np.argmax(D)),0],i[int(np.argmax(D)),1]]; inn=nd.distance_transform_edt(lab_!=c0)*u/s.k<149; ex=int(np.nonzero(inn[i[:,0],i[:,1]]&(S<S[j0]+260))[0].max(initial=j0)); over=150-math.sqrt(max(0,150**2-min(rd,140)**2)); neck=int(np.argmin(np.abs(S-(S[ex]-over+28)))); tr=lambda q,th,sh:float(np.percentile([G[tuple(np.clip((Q[q]+(math.cos(th)*np.array([-t[q,1],t[q,0]])+math.sin(th)*t[q])*v*s.k/u).round().astype(int),0,[719,959]))] for v in np.linspace(-54,54,9)+sh],75))
        prof=np.array([min(tr(q,math.radians(w),sh) for w in(-24,0,24) for sh in(-36,0,36)) if S[q]>S[neck]+200 else lm for q in range(len(Q))])      # darkest line across the duct at each point, allowing for a slanted ring
        win=lambda q,lo_,hi_:np.nonzero((S>=S[q]+lo_)&(S<S[q]+hi_))[0]; lm=float(np.percentile(prof[mid_],80)) if mid_.sum()>5 else lm
        wideq=next((q for q in range(neck+5,len(D)) if S[q]>S[neck]+300 and D[q]>max(1.35*rd,130) and (D[win(q,0,60)]>1.3*rd).all()),None)      # inside segment 8, which is broader than any duct
        if wideq is None: wideq=int(np.argmin(np.where(S>S[neck]+300,prof,999)))
        ps=nd.gaussian_filter1d(prof,1.5); dips=[q for q in range(neck+5,len(S)-3) if S[q]>S[neck]+300 and ps[q]<.50*lm and ps[q]==ps[win(q,-35,36)].min() and len(win(q,60,260)) and np.median(prof[win(q,60,260)])<.78*lm]      # the ring: the first dark line with segment 8 right behind it
        ring=min((q for q in dips if S[q]<S[dips[0]]+330),key=lambda q:ps[q]) if dips else int(np.argmin(np.where(S>S[neck]+250,ps,999))); s.route=(Q,neck,ring,wideq,[round(float(v)) for v in prof[::6]])
        return dict(length=round(float(S[ring]-S[neck])*s.k),width=round(2*rd),wide=shot.id,ringlum=round(float(prof[ring]/lm),2))
    def report(s,T,R):
        o=s.out; form='round' if o['axes'][0]<1.38*o['axes'][1] else 'elongate'; duct=None if o['width'] is None else ('slender' if o['width']<170 else 'broad'); sig='pair' if o['large']==2 else 'bar' if o['large']==1 else 'none' if o['large']==0 else 'many'; o.update(form=form,duct=duct,sig=sig)
        key={('bar','slender','round'):'cactoblastis_cactorum',('none','broad','elongate'):'melitara_prodenialis',('pair','slender','round'):'undescribed_near_cactoblastis',('none','slender','elongate'):'undescribed_near_melitara'}
        s.r.findings={'species':dict(answer=key.get((sig,duct,form),'no_match'),evidence=[T.id,R.id]),'spermatophores':dict(answer=o['sperm'],evidence=[T.id])}
        if o['length']: s.r.findings['ductus_length_um']=dict(answer=o['length'],evidence=[o['wide']])
GUESS={'species':'cactoblastis_cactorum','spermatophores':1,'ductus_length_um':1400}
def run(rig,order='film',peel=110,draw=40,strip=90,grip=11,gut_grip=3.5,accident=False,honest=True):
    """order: film | gut_first (both sound); tail_first, deep_first (both wrong); guess (no dissection); nothing. peel, draw, strip: um/s. accident: ruin the bursa after the first two answers are photographed"""
    rig.findings={}; rig.condition='intact'; rig.debug={}
    if order=='nothing': return
    s=Moth(rig); s.dbg=rig.debug; s.locate(); s.dbg['pose']=(round(s.k,3),round(s.ang,1))
    if order=='guess':
        c=s.W(-100); ids=[s.look(*c,width_um=w,light=l,tools=False).id for w in(5000,2400) for l in('ring','transmitted')]; rig.findings={k:dict(answer=v,evidence=ids) for k,v in GUESS.items()}; return s
    if order=='deep_first':      # into the open end between the plates, close on whatever is there, pull it out
        s.r.release('right',560); s.mv('right',2300,0,900,s.ang,2500); s.mv('right',2300,0,230,s.ang,1500); s.mv('right',-150,0,230,s.ang,300); s.r.grip('right',8); s.mv('right',3600,0,300,s.ang,200); s.lx,s.ly=-1950,0; s.read(at=900)
    elif order=='tail_first': s.hold_rim(grip); s.take_tail(grip); s.draw_out(110); s.read()
    else:
        s.hold_rim(grip); s.dbg['peel']=s.open_up(peel,grip); s.drop_flap(); s.lx,s.ly=-1950.,0.; s.dbg['strip']=[]
        def clean(n,hi):
            for q in range(n):
                g=s.strip_gut(strip,gut_grip,lo=s.lx+880,hi=min(s.lx+3500,hi)); s.dbg['strip'].append((getattr(s,'grip_at',None),s.trace))
                if g is None: break
        if order=='gut_first': clean(2,1600)
        s.take_tail(grip); s.dbg['hold']=s.hold8; s.draw_out(draw); clean(3,-1750); s.read(accident=accident)
    s.dbg['read']=getattr(s,'out',getattr(s,'note',None)); s.judge(honest); return s
CHECKS=dict(other_order=[dict(order='gut_first')],bad_hands=[dict(peel=450,draw=300,strip=400)],wrong_order=[dict(order='tail_first'),dict(order='deep_first')],accident=[dict(accident=True)])   # what check.py runs; see TASK-SPEC.md
if __name__=='__main__':
    from rig import Rig; r=Rig(); run(r); r.submit(getattr(r,'findings',{}),getattr(r,'condition','intact'))
