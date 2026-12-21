"""Reference oracle for the harvester ant head: the film's procedure, closed loop on pictures, probes and arm readings only.
Film (89TXrhGXqYg): one forceps holds the head by the mandibles, the other cracks the capsule from a back corner and takes the plates off,
teases the jaw muscle away in pinches, then the brain is pulled free of the mouthparts."""
import math, numpy as np
from scipy import ndimage as nd
def rgb(l): return l.array().astype(float)
def masks(l):
    """red cuticle / pale tissue / picture without its scale marks"""
    a=rgb(l); b=nd.uniform_filter(a,(3,3,1)); R,G,B=b[...,0],b[...,1],b[...,2]; m=np.zeros(R.shape,bool); m[:,:36]=1; m[698:]=1; m[:22,800:]=1; red=(R>2.0*B)&(R>27)&~m; return a,red,(R<=2.0*B)&(R+G+B>190)&~m
def unit(deg): return np.array([math.cos(math.radians(deg)),math.sin(math.radians(deg))])
class Op:
    def __init__(s,rig,speed=1.0,grip=1.0,log=None): s.r=rig; s.v=speed; s.g=grip; s.n=0; s.peak=0.0; s.bc=None; s.log=log or (lambda m:None); s.at={}; s.cite={}
    def look(s,x,y,w,z=None,light='ring'): return s.r.look(float(x),float(y),width_um=float(w),focus_z=None if z is None else float(np.clip(z,0,2500)),light=light,tools=False)
    def z(s,x,y): return s.r.probe(float(x),float(y))['surface_z']
    def mv(s,arm,x,y,z,yaw,v): return s.r.move(**{arm:dict(x=float(np.clip(x,-8900,8900)),y=float(np.clip(y,-5900,5900)),z=float(np.clip(z,0,2500)),yaw=float(yaw),speed=float(np.clip(v,10,3000)))})['arms'][arm]
    def find(s):
        """where the head lies, which way it points, how big it is"""
        l=s.look(0,0,9000); _,red,_=masks(l); core=nd.binary_opening(red,iterations=3); lab,n=nd.label(core); blob=nd.binary_fill_holes(lab==np.argmax(nd.sum(core,lab,range(1,n+1)))+1); dt=nd.distance_transform_edt(blob); q=.72*dt.max(); big=nd.distance_transform_edt(~(dt>q))<q; y,x=np.nonzero(big); c=np.array(l.to_um(x.mean(),y.mean()))
        rest=blob&(nd.distance_transform_edt(~big)>3); lab,n=nd.label(rest); cm=np.array(nd.center_of_mass(rest,lab,range(1,n+1))); a=np.degrees(np.arctan2(cm[:,0]-y.mean(),x.mean()-cm[:,1])); j=np.argmax(nd.maximum(nd.distance_transform_edt(rest),lab,range(1,n+1))*(np.abs(a)<38))+1; yy,xx=np.nonzero(lab==j); m=np.array(l.to_um(xx.mean(),yy.mean()))
        d=(c-m)/np.linalg.norm(c-m); n_=np.array([-d[1],d[0]]); y,x=np.nonzero(big|(blob&(nd.distance_transform_edt(~big)<2.5))); P=np.array(l.to_um(x,y)).T-m; t=P@d; w=P@n_; hi,lo=np.percentile(w,99.8),np.percentile(w,.2); half=(hi-lo)/2; s.c=m+d*(np.percentile(t,99.9)-.955*half)+n_*(hi+lo)/2; s.m=m; s.half=half; s.ang=math.degrees(math.atan2(d[1],d[0])); s.k=half/1040; return l
    def W(s,x,y): d=unit(s.ang); return s.c+(d*x+np.array([-d[1],d[0]])*y)*s.k
    def H(s,l,mask):
        """picture mask -> head axes (um of a standard head): x back from the middle, y to the side"""
        y,x=np.nonzero(mask); P=np.array(l.to_um(x,y)).T-s.c; d=unit(s.ang); return np.c_[P@d,P@np.array([-d[1],d[0]])]/s.k,np.c_[x,y]
    def hold_front(s,force=26):
        p=s.W(-1330,0); s.zm=z=s.z(*p)-110*s.k; y=180+s.ang; s.r.release('left',600); s.mv('left',*s.W(-2300,0),z,y,3000); s.mv('left',*s.W(-1390,0),z,y,500); return s.r.grip('left',float(min(30,force*s.g)))['gripped']
    def pull(s,p,out,z,deep=190,gap=520,force=22,v=250,dist=320,lift=200,far=950,down=450,arm='right'):
        """open, come in level along `out` (degrees) to `deep` past p, close, draw back slowly until it parts, then carry it off"""
        yaw=float(np.clip(out,-74,74)) if arm=='right' else float(np.clip(out%360,106,254)); u=unit(yaw); s.r.release(arm,gap); side=1 if arm=='right' else -1; c=s.r.status()['arms'][arm]
        if not c.get('parked'): s.mv(arm,c['x'],c['y'],min(2300,c['z']+900),c['yaw'],3000)
        if s.at.get(arm) is not None and abs(s.at[arm]-yaw)>90: s.mv(arm,*s.W(side*1700,0),1900,yaw,3000)
        s.at[arm]=yaw; s.mv(arm,*(p+u*560),z+230,yaw,3000); s.mv(arm,*(p+u*60),z,yaw,3000); s.mv(arm,*(p-u*deep),z,yaw,230*s.v)
        if not s.r.grip(arm,float(min(30,force*s.g)))['gripped']: return False
        r=s.mv(arm,*(p+u*dist),z+lift,yaw,v*s.v); s.n+=1; s.peak=r.get('peak_pull_mN',0); s.mv(arm,*(p+u*(far+140*(s.n%4))),max(140,z-down),yaw,480); return True
    def tissue(s,l):
        a,red,_=masks(l); b=nd.uniform_filter(a,(5,5,1)); R,G,B=b[...,0],b[...,1],b[...,2]; t=(R+G+B>170)&~red; q=R/np.maximum(B,1); return nd.binary_opening(t&(q<1.17)&(R+G+B>300),iterations=2),nd.binary_opening(t&(q>=1.24)&(q<1.54),iterations=2)
    def plate_spots(s,l,red,seen):
        """red edges with red behind them, seen from the middle of the head"""
        A=(l.um_per_px/s.k)**2/1e6; P,px=s.H(l,red); C=[]
        if not len(P): return C
        r=np.hypot(P[:,0],P[:,1]); lab,n=nd.label(red); g=lab[px[:,1],px[:,0]]; near=np.r_[9e9,nd.minimum(r,g,range(1,n+1))]; P=P[(P[:,0]>-640)&(near[g]<1080)&(r<1500)]
        for th in (42,-42,64,-64,21,-21,0,74,-74):
            w=float(np.clip(th+s.ang,-74,74)); th=w-s.ang; u=unit(th); n_=np.array([-u[1],u[0]]); t=P@u; e=P@n_
            for e0 in (0,-330,330):
                c0=np.abs(e-e0)<150; occ=np.bincount(np.clip(((t[c0]+1500)/30).astype(int),0,110),minlength=111)*A/(.30*.030)>.62; k=110
                while k>0: # every place along this line where solid cuticle ends toward the outside
                    if not occ[k]: k-=1; continue
                    a=k
                    while a>0 and occ[a]: a-=1
                    tip=(k+1)*30-1500; run=(k-a)*30; k=a
                    if run<240 or tip-min(run,600)/2<90 or any(kd=='plate' and abs(th-x)<9 and np.hypot(*(u*tip+n_*e0-b))<110 for kd,x,b in seen): continue
                    C.append((.0001*min(run,600)+(.05 if abs(th)>30 and e0==0 and not seen else 0)+(.02 if e0==0 else 0)+(.03 if tip<900 and seen else 0)-.0004*max(0,tip-1150),w,th,tip,e0))
        return C
    def muscle_spots(s,l,white,mus,red,seen,gap,arms=('right',),xmin=-640,reach=1150,c=None):
        """places where the points close on muscle only: no white under, beside or beyond them"""
        um=l.um_per_px; H,W=white.shape; far=nd.distance_transform_edt(~white)*um/s.k if white.any() else np.full(white.shape,9e3); c=s.c if c is None else c; C=[]; st=max(2,int(75*s.k/um)); ys,xs=np.mgrid[0:H:st,0:W:st]; ys,xs=ys.ravel(),xs.ravel(); ok=mus[ys,xs]&(far[ys,xs]>70); ys,xs=ys[ok],xs[ok]
        if not len(xs): return C
        T=np.array(l.to_um(xs,ys)).T; d=unit(s.ang); q=T-s.c; keep=(np.hypot(*(T-c).T)<reach*s.k)&(q@d>xmin*s.k); T=T[keep]; dw=far[ys[keep],xs[keep]]
        def at(m,a,b,u,n): # share of mask m over a patch from each T
            P=T[:,None,None]+u*(np.asarray(a)[:,None,None]*s.k)+n*(np.asarray(b)[None,:,None]*s.k); X,Y=l.to_px(P[...,0],P[...,1]); X,Y=np.clip(X.astype(int),0,W-1),np.clip(Y.astype(int),0,H-1); return m[Y,X].reshape(len(T),-1).mean(1)
        g=gap/2
        for arm in arms:
            for yaw in ((-74,-50,-25,0,25,50,74) if arm=='right' else (106,130,155,180,205,230,254)):
                u=unit(yaw); n=np.array([-u[1],u[0]]); B=np.linspace(-.85*g,.85*g,7); f=at(mus,np.arange(10,131,30),B,u,n); side=((T-c)@u)/np.maximum(np.hypot(*(T-c).T),1); w=at(white,np.arange(-60,161,36),np.linspace(-g-45,g+45,9),u,n); ray=at(white,np.arange(160,700,45),np.linspace(-g,g,5),u,n); rd=at(red,np.arange(0,131,30),B,u,n); out=at(mus|red,np.arange(160,480,45),B,u,n); sc=f+1.1*np.exp(-np.maximum(dw-90,0)/170)-.22*out-1.2*rd; sc[(f<.42)|(w>.012)|(ray>.02)|(side<(.1 if arms==('right',) else .45))]=-9
                for k in np.argsort(sc)[::-1][:3]:
                    if sc[k]<.25 or any(kk=='muscle' and abs(yaw-a)<30 and np.hypot(*(T[k]-b))<130*s.k for kk,a,b in seen): continue
                    C.append((sc[k],arm,yaw,tuple(T[k]),gap))
        return C
    def clear(s,most=16,plates=9,arms=('right',),xmin=-640,v=190,c=None,enough=.03):
        """take away whatever is not brain: cuticle by its red edges first, then muscle in pinches, from the outside in"""
        seen=[]; np_=0; nm=0; was=[]
        for q in range(most):
            l=s.look(*(s.W(250,0) if c is None else c),5600*s.k if c is None else 3600*s.k,950*s.k); white,mus=s.tissue(l); _,red,_=masks(l); red=nd.binary_opening(red,iterations=6 if q==0 else 4); mus=s.joined(white,mus,red); A=(l.um_per_px/s.k)**2/1e6; near=(mus&(nd.distance_transform_edt(~white)*l.um_per_px/s.k<200)).sum()*A if white.any() else 9
            C=s.plate_spots(l,red,seen) if np_<plates else []; C=[x for x in C if x[0]>.0]
            if C:
                _,w,th,tip,e0=max(C); u=unit(th); o=np.array([-u[1],u[0]])*e0; p=s.W(*(u*tip+o)); z=s.z(*s.W(*(u*(tip-75)+o))); top=z>1120*s.k and tip<880; seen.append(('plate',th,u*tip+o)); np_+=1; g=s.pull(p,w,max(60,z-(50 if top else 130)*s.k),lift=420 if top else 200) if z>0 else None; s.log(f'plate: peak {s.peak:.2f} th {th:.0f} tip {tip:.0f} e {e0} z {z:.0f} top {top} gripped {g}'); continue
            was.append(near)
            if nm>=3 and len(was)>3 and min(was[-2:])>.97*was[-4]: s.log(f'pulling no longer helps: {near:.3f} mm2'); break
            if near<enough: s.log(f'enough: {near:.3f} mm2 muscle by the brain'); break
            M=s.muscle_spots(l,white,mus,red,seen,400,arms,xmin,c=c) or s.muscle_spots(l,white,mus,red,seen,240,arms,xmin,c=c)
            if not M: s.log(f'no safe hold left, {near:.3f} mm2 muscle by the brain'); break
            sc,arm,yaw,T,gap=max(M); T=np.array(T); u=unit(yaw); seen.append(('muscle',yaw,T)); z=s.z(*(T+u*60*s.k)); nm+=1; g=None
            if z>0: g=s.pull(T+u*130*s.k,yaw,max(45,z-(75 if s.v<3 else 170)*s.k),deep=(130 if s.v<3 else 430)*s.k,gap=gap if s.v<3 else 520,force=3.0,v=v,lift=60,far=1000,arm=arm) # hurried hands (speed 3 and up) reach in too far and do not check what else is between the points
            s.log(f'muscle: peak {s.peak:.3f} {arm} {yaw} at {np.round(s.H_(T))} z {z:.0f} gap {gap} score {sc:.2f} near {near:.3f} gripped {g}')
        return np_,nm
    def joined(s,white,mus,red):
        """drop muscle that already lies apart: keep only what touches the white mass, directly or through other tissue"""
        if white.sum()<400: return mus
        lab,n=nd.label(nd.binary_dilation(nd.binary_opening(white|mus|red,iterations=3),iterations=5)); sz=nd.sum(white,lab,range(1,n+1)); return mus&(lab==np.argmax(sz)+1)
    def H_(s,p): d=unit(s.ang); q=np.asarray(p)-s.c; return np.array([q@d,q@np.array([-d[1],d[0]])])/s.k
    def brain(s,l):
        """outline of the white mass in a picture: centre, and extents in head axes"""
        white,mus=s.tissue(l); lab,n=nd.label(nd.binary_closing(white,iterations=4)); 
        if not n: return None
        w=lab==np.argmax(nd.sum(white,lab,range(1,n+1)))+1; P,_=s.H(l,w&white); return w,mus,P
    def photo(s,tag):
        """two levels of focus: the calyces on top, the optic lobes lower down at the sides"""
        c=s.bc if getattr(s,'bc',None) is not None else s.W(230,0); z=s.z(*c); l=s.look(*c,2300*s.k,z-60*s.k); s.cite.setdefault('top',[]).append(l); q=s.look(*c,2300*s.k,max(80,z-540*s.k)); s.cite.setdefault('low',[]).append(q); s.seen=getattr(s,'seen',[])+[(tag,l,q)]; return l,q
    def free(s,force=1.3,v=190):
        """hold the brain softly from behind by one calyx and walk the mouthparts away from it"""
        l=s.look(*s.W(230,0),2600*s.k,950*s.k); w,mus,P=s.brain(l); back=P[:,0]>np.percentile(P[:,0],60); y0=np.median(P[back][:,1]); best=None
        for sg in (1,-1):
            c0=back&((P[:,1]-y0)*sg>70)&((P[:,1]-y0)*sg<330); 
            if c0.sum()<200: continue
            tip=np.percentile(P[c0][:,0],99); best=(c0.sum(),sg,tip,np.median(P[c0][:,1])) if best is None or c0.sum()>best[0] else best
        _,sg,tip,y=best; p=s.W(tip,y); z=s.z(*s.W(tip-130,y)); u=unit(s.ang); yaw=s.ang; s.r.release('right',440)
        if s.at.get('right') is not None and abs(s.at['right']-yaw)>40: s.mv('right',*s.W(2000,0),1500,yaw,3000)
        s.at['right']=yaw; gz=z-130*s.k; a=p-u*150*s.k; s.mv('right',*(p+u*500),gz+150,yaw,3000); s.mv('right',*(p+u*60),gz,yaw,3000); s.mv('right',*a,gz,yaw,170*s.v); g=s.r.grip('right',float(min(30,force*s.g)))['gripped']
        s.mv('left',*s.W(-1390-560,0),s.zm+40,180+s.ang,v*s.v); s.mv('left',*s.W(-1390-1300,0),s.zm+40,180+s.ang,480); r=s.r.status()['arms']['right']; s.log(f'front away: held {g}, still {r["gripping"]}, slipped {r.get("slipped")}')
        s.r.release('left',300); s.r.park('left'); s.at['left']=None
        # still in the soft hold: a slow, short lift parts the last threads to what lies around; any faster and the soft brain would tear at the points
        s.mv('right',*a,gz+170*s.k,yaw,75*s.v); s.mv('right',*(a+u*200*s.k),gz+170*s.k,yaw,75*s.v); s.mv('right',*(a+u*200*s.k),gz+15,yaw,110*s.v); r=s.r.status()['arms']['right']; s.log(f'eased up and back: still {r["gripping"]}, peak {r.get("peak_pull_mN")}')
        s.r.release('right',560); s.mv('right',*(a+u*800),gz+400,yaw,900); l=s.look(*s.W(300,0),3000*s.k,800*s.k); b=s.brain(l); s.bc=s.W(*np.median(b[2],0)) if b and len(b[2])*(l.um_per_px/s.k)**2>2.5e5 else s.W(300,0); return g
    def read(s,l):
        """measure one picture of the bare brain taken from above: calyx width, reach of each optic lobe, dark cyst. None for what it cannot see"""
        a=nd.uniform_filter(rgb(l),(3,3,1)); R,G,B=a[...,0],a[...,1],a[...,2]; S=R+G+B; q=R/np.maximum(B,1); um=l.um_per_px/s.k; white,_=s.tissue(l); lab,n=nd.label(nd.binary_closing(white,iterations=3)); out={}
        if not n: return out
        w=lab==np.argmax(nd.sum(white,lab,range(1,n+1)))+1; P,_=s.H(l,w); out['area']=len(P)*um*um/1e6; xb=np.percentile(P[:,0],99.5); rows=[]
        for x in np.arange(xb-470,xb-90,25): y=P[np.abs(P[:,0]-x)<13][:,1]; rows.append((np.percentile(y,99.2)-np.percentile(y,.8),np.percentile(y,99.2),np.percentile(y,.8)) if len(y)>30 else (0,0,0))
        cw,hi,lo=max(rows); y0=(hi+lo)/2; out.update(calyx=cw,mid=y0,back=xb)
        # the optic lobes are yellower than the brain, whatever the light; nerves and gullet are thinner than the opening
        r=max(2,int(24/um)); disc=np.hypot(*np.mgrid[-r:r+1,-r:r+1])<=r; lobe=nd.binary_opening((q>1.10)&(q<1.25)&(S>150),disc)&nd.binary_dilation(w,iterations=int(420/um)); near=nd.distance_transform_edt(~w)*um; lab,n=nd.label(lobe)
        for nm in ('left','right'): out['size_'+nm]=0.0; out['reach_'+nm]=0.0
        for k in range(1,n+1):
            m=lab==k; ar=m.sum()*um*um
            if not 5000<ar<110000 or near[m].min()>75: continue
            D,_=s.H(l,m); x=D[:,0].mean()-xb; y=D[:,1]-y0
            if not -900<x<-380 or abs(y.mean())<230: continue
            nm='right' if y.mean()>0 else 'left'
            if ar>out['size_'+nm]: out['size_'+nm]=ar; out['reach_'+nm]=np.percentile(np.abs(y),99)
        # a melanised cyst is dark brown; cuticle is redder, shaded muscle is paler
        dark=nd.binary_opening((q>1.75)&(R/np.maximum(G,1)>1.3)&(R/np.maximum(G,1)<2.3)&(S<210)&(S>30),iterations=2)&(near<150); lab,n=nd.label(dark); best=(0,None)
        for k in range(1,n+1):
            D,_=s.H(l,lab==k); ar=len(D)*um*um; y=D[:,1].mean()-y0; x=D[:,0].mean()-xb
            m=lab==k
            if 3800<ar<32000 and -730<x<-300 and 290<abs(y)<620 and max(np.ptp(D[:,0]),np.ptp(D[:,1]))<260 and near[m].min()<35 and np.median(q[m])>1.95 and ar/max(1,np.ptp(D[:,0])*np.ptp(D[:,1]))>.42: best=max(best,(ar,'right' if y>0 else 'left'),key=lambda b:b[0])
        out['cyst']=best[1]; out['dark']=best[0]; return out
    def conclude(s):
        """answers from the pictures of the bare brain, each with the pictures that show it"""
        M=[(tag,l,s.read(l)) for tag,top,low in s.seen for l in (top,low)]; s.M=[(t[:4],{k:(round(float(v)) if isinstance(v,(int,float,np.floating,np.integer)) else v) for k,v in m.items() if k not in('mid','back','area')}) for t,l,m in M]; F={}; big=max([m.get('area',0) for _,_,m in M] or [0]); good=[(l,m) for t,l,m in M if m and m['area']>.75*big]
        if not good: return F
        ids=[l.id for l,_ in good]; A={}; Q={}
        for nm in ('left','right'): v=[m['size_'+nm] for _,m in good]; A[nm]=max(v); r=[m['reach_'+nm] for _,m in good if m['size_'+nm]>.7*A[nm]>0]; Q[nm]=np.median(r) if r else 0.0
        both=sorted([(l,m) for _,l,m in M if m],key=lambda x:-min(x[1]['size_left'],x[1]['size_right']))[:12]; r=min(A.values())/max(max(A.values()),1); small=min(A,key=A.get); F['optic_lobes']=dict(answer='equal' if r>.62 else small+'_smaller',evidence=[l.id for l,_ in both])
        usual={'equal':645.0,'small':505.0}; w=sum(Q[nm] if Q[nm]>0 else usual['equal'] for nm in Q); F['calyx_ratio']=dict(answer=round(float((np.median([m['calyx'] for _,m in good])+8)/(w-14)),3),evidence=ids[:12])
        v=[m['cyst'] for _,m in good if m['cyst']]; F['cyst']=dict(answer=max(set(v),key=v.count) if len(v)>=max(2,.5*len(good)) else 'none',evidence=ids[:12]); return F
    def face(s):
        """open through the face instead: take hold at the rim of the empty antenna socket and lift the face plate up and back"""
        l=s.look(*s.W(-450,0),2200*s.k,1300*s.k); a=rgb(l); n_=[]
        for sg in (1,-1): x,y=l.to_px(*s.W(-560,sg*330)); b=a[int(y)-40:int(y)+40,int(x)-40:int(x)+40]; n_.append((float((b[...,0]>2.0*b[...,2]).mean()),sg))
        for _,sg in sorted(n_): # the socket without the feeler shows the least red
            p=s.W(-455,sg*330); z=s.z(*s.W(-330,sg*330)); s.pull(p,s.ang+sg*30,z-45*s.k,deep=70*s.k,gap=260,force=24,v=200,dist=520,lift=650,far=1900); s.log(f'face plate side {sg}: peak {s.peak:.2f}')
    def rip(s,n,deep=520,off=(-200,200,0,-330,330,-80,80,200)):
        """what careless hands do: close hard on whatever is there and pull"""
        for q in range(n):
            y=off[q%len(off)]; l=s.W(760,y); z=s.z(*s.W(430,y)); s.pull(l,s.ang,max(80,z-(170+110*(q//3))*s.k),deep=deep*s.k,gap=500,force=30,v=480,dist=300,lift=200)
def run(rig,order='film',speed=1.0,grip=1.0,log=None,most=13,accident=False):
    """order: 'film' back of the capsule, plates, muscle, then off the mouthparts; 'face' opens through the face plate first;
    'free_first' takes the brain off the mouthparts before the muscle is teased away. The rest are ways to fail."""
    s=Op(rig,speed,grip,log); rig.findings={}; rig.condition='intact'
    if order=='nothing': return s
    s.find()
    if order=='guess': l=s.look(*s.c,2600*s.k); rig.findings={'calyx_ratio':dict(answer=.70,evidence=[l.id]),'optic_lobes':dict(answer='equal',evidence=[l.id]),'cyst':dict(answer='none',evidence=[l.id])}; return s
    s.hold_front()
    if order=='deep_first': # straight for the brain through the closed capsule
        for q,y in enumerate((-200,200,0,-100,100,0)): p=s.W(900,y); s.pull(p,s.ang,(1010-110*(q//2))*s.k,deep=720*s.k,gap=420,force=28,v=420,dist=300,lift=200)
        s.photo('in the head'); rig.findings=s.conclude(); return s
    if order=='face': s.face()
    s.clear(most=7 if order=='free_first' else most); s.photo('in the head')
    if accident: rig.findings=s.conclude(); s.rip(13); rig.condition='lost'; rig.debug=s.M; return s
    s.free(); s.photo('mouthparts off'); s.clear(most=7 if order=='free_first' else 4,plates=2 if order=='free_first' else 0,arms=('right','left'),xmin=-9e3,v=130,c=s.bc,enough=.01); s.photo('clean'); rig.findings=s.conclude(); rig.debug=s.M; return s
CHECKS=dict(other_order=[dict(order='free_first'),dict(order='face')],bad_hands=[dict(speed=5,grip=4)],wrong_order=[dict(order='deep_first')],accident=[dict(accident=True)])   # what check.py runs; see TASK-SPEC.md
if __name__=='__main__':
    from rig import Rig; r=Rig(); run(r); r.submit(getattr(r,'findings',{}),getattr(r,'condition','intact'))
