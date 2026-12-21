"""Reference oracle for the fruit fly ovaries: the Manchester film's procedure, steered only by pictures, probes and arm readings."""
import sys, math, numpy as np
from scipy import ndimage as nd
def px_um(s,m): y,x=np.nonzero(m); u=s.um_per_px; cx,cy=s['center']; return np.c_[cx+(x-480)*u,cy-(y-360)*u]
def frame(m): m=m.copy(); m[700:]=False; m[:,:40]=False; m[:24,780:]=False; return m
def masks(s):
    """tissue classes by colour: pale = ovary, oviduct, uterus; tan = cuticle and gut; yellow = tubules; red = eyes; dark brown = spermathecae"""
    a=s.array().astype(float); a=np.stack([nd.uniform_filter(a[...,k],3) for k in range(3)],-1); R,G,B=a[...,0],a[...,1],a[...,2]; V=a.max(2); sat=(V-a.min(2))/np.maximum(V,1); steel=(sat<.07)&(np.abs(R-B)<6)
    return dict(a=a,V=V,sat=sat,pale=(V>88)&(sat<.24),warm=(V>70)&(sat>=.24)&(R>=G*.98),yellow=(V>90)&(sat>.24)&(G>R*.90),red=(R>60)&(R>2.2*G)&(R>2.2*B),brown=(R>32)&(R<130)&(R>1.55*G)&(R>1.9*B),any=(V>70))
def big(m,n): lab,k=nd.label(m); z=np.bincount(lab.ravel()); z[0]=0; return (z>=n)[lab]
class Ops:
    """everything the operator knows: the body frame it measured, and the rig"""
    def __init__(o,rig,hurry=1.0): o.rig=rig; o.shots={}; o.hurry=hurry; o.tl=[]; o.z=400; o.tail=np.array([9e9,9e9])
    def look(o,p,w,tag=None,**k): s=o.rig.look(float(np.clip(p[0],-8900,8900)),float(np.clip(p[1],-5900,5900)),width_um=float(w),**k); o.shots[tag or s.id]=s; return s
    def probe(o,p): return o.rig.probe(float(p[0]),float(p[1]))['surface_z']
    def W(o,x,y=0.0): return o.org+o.d*(x*o.k)+o.e*(y*o.k)
    def B(o,P): q=np.asarray(P)-o.org; return np.stack([q@o.d/o.k,q@o.e/o.k],-1)
    def find(o):
        s=o.look((0,0),8000,'whole',tools=False); m=masks(s); red=big(frame(m['red']),30); E=px_um(s,red); eye=E.mean(0)
        body=nd.binary_opening(frame(m['warm']&(m['V']>80))|red,iterations=9); body=big(body,400); P=px_um(s,body); c=P.mean(0); w,v=np.linalg.eigh(np.cov((P-c).T)); d=v[:,1]; d=d if d@(eye-c)>0 else -d
        tail=c+d*((P-c)@d).min(); s=o.look(tail+d*500,2600,'tail',tools=False); m=masks(s); b=nd.binary_opening(frame(m['warm']|m['pale']|(m['V']>55)),iterations=5); lab,n=nd.label(b); h=lab[360,480]; b=lab==(h if h else np.bincount(lab.ravel())[1:].argmax()+1); P=px_um(s,b)
        # midline of the abdomen, slice by slice
        e=np.array([-d[1],d[0]]); t=(P-tail)@d; q=(P-tail)@e; lo=t.min(); ts=np.arange(lo+120,lo+900,60); mid=np.array([(q[(t>x)&(t<=x+60)].max()+q[(t>x)&(t<=x+60)].min())/2 for x in ts]); f=np.polyfit(ts+30,mid,1); d2=d+e*f[0]; d2/=np.linalg.norm(d2); p0=tail+d*lo+e*np.polyval(f,lo); o.d=d2; o.e=np.array([-d2[1],d2[0]]); o.k=((eye-p0)@d2)/2575.0; o.org=p0+d2*1440*o.k; o.ang=math.degrees(math.atan2(d2[1],d2[0])); return o
    def arm(o,a,p,z,yaw,speed): speed=min(3000,speed*o.hurry); return o.rig.move(**{a:dict(x=float(p[0]),y=float(p[1]),z=float(z),yaw=yaw,speed=speed)})['arms'][a]
    def pin_thorax(o):
        p=o.W(470); z=o.probe(p); o.arm('right',p,z+250,-15,2500); o.arm('right',p,z+30,-15,900); r=o.rig.pin('right'); o.rig.park('right'); return r['through_tissue']
    def take_tip(o,force):
        z=o.probe(o.W(-1330))-112*o.k; yaw=180+o.ang; o.rig.release('left',min(600,330*o.k)); o.arm('left',o.W(-2300),z,yaw,2500); o.arm('left',o.W(-1292),z,yaw,500); o.z=z; return o.rig.grip('left',force)['gripped']
    def draw(o,far,speed,x0=-1292,step=260,watch=None):
        """pull back along the body axis; stops when the grip is lost"""
        x=x0; load=[]
        while x>x0-far:
            x=max(x-step,x0-far); a=o.arm('left',o.W(x),o.z,180+o.ang,speed); load.append(a['peak_pull_mN'])
            if not a['gripping']: return x,False,load
            if watch and watch(x): break
        return x,True,load
    def slide(o,p,z,reach,yaw,speed=300):
        """bring the lower blade in low from the side so it passes under the tissue; the tip ends `reach` beyond p"""
        a=math.radians(yaw); h=np.array([math.cos(a),math.sin(a)]); p=np.asarray(p,float); o.arm('right',p+h*520,max(z+500,900),yaw,2500); o.arm('right',p+h*520,z,yaw,1200); o.arm('right',p-h*reach,z,yaw,speed)
    def out(o,yaw,dist=650): q=o.rig.status()['arms']['right']; a=math.radians(yaw); o.arm('right',(q['x']+dist*math.cos(a),q['y']+dist*math.sin(a)),q['z'],yaw,600); o.arm('right',(q['x']+dist*math.cos(a),q['y']+dist*math.sin(a)),1000,yaw,2500)
    def across(o,s,m,p):
        """come in from whichever side has less tissue in the way of the blade"""
        best=[]; t=nd.binary_dilation(m['any'],iterations=3)
        for y in(max(-75,min(75,o.ang-90)),max(-75,min(75,o.ang+90))):
            a=math.radians(y); h=np.array([math.cos(a),math.sin(a)]); n=0
            for q in np.arange(90,430,12):
                for w in(-30,0,30): x=p+h*q+np.array([-h[1],h[0]])*w; i,j=s.to_px(*x); n+=bool(0<=i<960 and 0<=j<700 and t[int(j),int(i)])
            best.append((n+abs(abs(y)-90)*.15,y))
        return min(best)[1]
    def landmarks(o,x,w=2000,tag='tract'):
        """the two dark spermathecae sit where the uterus ends and the common oviduct begins"""
        s=o.look(o.W(x),w,tag,focus_z=o.z+30); m=masks(s); b=big(nd.binary_opening(frame(m['brown']),iterations=2),40); P=o.B(px_um(s,b)) if b.any() else np.zeros((0,2)); return s,m,(np.median(P,axis=0) if len(P) else None)
    def slab(o,s,m,x0,x1,kind='pale',y=None,r=260):
        P=o.B(px_um(s,big(frame(m[kind]),60))); q=P[(P[:,0]>x0)&(P[:,0]<x1)]; q=q if y is None else q[np.abs(q[:,1]-y)<r]; return q
    def stub_site(o,s,least=5200):
        """where to take hold: cream-coloured, thin tissue (oviduct) that runs into an ovary, away from white, thick tissue (the ovary itself)"""
        m=masks(s); u=s.um_per_px; disk=lambda r: (lambda n: np.hypot(*np.mgrid[-n:n+1,-n:n+1])<=r/u)(max(1,int(r/u))); pale=big(frame((m['V']>60)&(m['sat']<.27)&(m['a'][...,0]>m['a'][...,2]*1.04)),80)
        a=np.stack([nd.uniform_filter(m['a'][...,k]*pale,9)/np.maximum(nd.uniform_filter(pale.astype(float),9),.2) for k in range(3)],-1); sat=(a.max(2)-a.min(2))/np.maximum(a.max(2),1); thick=nd.binary_opening(pale,disk(62*o.k)); cream=pale&(sat>.125)&(a.max(2)>105); duct=big(cream&~nd.binary_dilation(thick&(sat<.14),disk(18)),int(min(2600,least)/u/u))
        brown=big(nd.binary_opening(frame(m['brown']),iterations=1),int(70/u/u)); ov=big(thick&(sat<.14),int((45000 if least>5000 else 20000)/u/u))
        if duct.sum()<40 or not ov.any(): return None
        D=nd.distance_transform_edt(~ov)*u; lab,n=nd.label(nd.binary_dilation(duct|brown,disk(13))); best=None
        for k in range(1,n+1):
            q=px_um(s,(lab==k)&duct)
            if len(q)*u*u<least: continue
            v=min(400,max(0,np.percentile(D[(lab==k)&duct],4)-35))-min(260,.006*len(q)*u*u)
            if best is None or v<best[0]: best=(v,q,k)
        if best is None: return None
        b=(best[1]-o.org)@np.c_[o.d,o.e]; x0,x1=np.percentile(b[:,0],[1,99]); keep=None; Q=px_um(s,ov)
        for xt in np.arange(x0+60*o.k,x1,15):      # slide the pads along it: as much duct as possible, as little ovary as possible
            w=b[(b[:,0]>xt-132)&(b[:,0]<xt)]
            if len(w)*u*u<160: continue
            lo,hi=np.percentile(w[:,1],[2,98]); gap=min(590,hi-lo+70*o.k); c=o.org+o.d*xt+o.e*(lo+hi)/2; z=(Q-c)@np.c_[o.d,o.e]; bad=((z[:,0]<30)&(z[:,0]>-150)&(np.abs(z[:,1])<gap/2+30)).sum(); score=len(w)-2.5*bad-.15*len(w)*(gap/300)
            if keep is None or score>keep[0]: keep=(score,c,gap,hi-lo)
        return None if keep is None else (keep[1],keep[2],keep[3],dict(duct=duct))
    def fetch(o,at,force=1.5,w=2000,lower=0):
        """find an oviduct stub near `at` (body frame), take it, draw gently, and carry what hangs on it into the drop"""
        s=o.look(o.W(*at),w,'fetch',focus_z=o.z,tools=False); r=o.stub_site(s) or o.stub_site(s,2400) or o.stub_site(s,1100)      # tubules lying across the duct can cut its picture into small pieces
        if r is None: return 'no stub seen'
        c,gap,wd,info=r; D=px_um(s,info['duct']); q=(D-c)@np.c_[o.d,o.e]; D=D[(q[:,0]>-115)&(q[:,0]<5)&(np.abs(q[:,1])<gap/2)]
        if len(D)<18: return 'stub too small'
        e=(D-c)@o.e; zs=[o.probe(D[np.argmin(np.abs(e-np.quantile(e,f))+.2*np.abs((D-c)@o.d+60))]) for f in(.12,.38,.62,.88)]; zs=[v for v in zs if v>60] or [o.z]; z=float(np.median(zs))-(38+lower)*o.k
        o.rig.release('left',float(min(600,gap))); o.arm('left',c-o.d*30,1000,180+o.ang,2500); o.arm('left',c,max(18,z),180+o.ang,350); o.st=tuple(float(round(v)) for v in (*o.B(c),gap,z))
        if not o.rig.grip('left',force)['gripped']: return 'nothing in the grip'
        x,y=o.B(c); ok=o.tow('left',o.W(x-520,y),z+70,180+o.ang,55,limit=.6,lo=40,hi=90); pull=max(v for v,_ in o.tl[-3:])
        if not ok or pull<.04: o.rig.release('left',330*o.k); a=o.rig.status()['arms']['left']; o.arm('left',(a['x'],a['y']),1000,a['yaw'],900); o.rig.park('left'); return 'lost it'
        return 'carried' if o.carry('left') else 'slipped on the way'
    def left_behind(o):
        """white, thick tissue still lying between the body and where the tail was"""
        s=o.look(o.W(-1750),3600,'behind',focus_z=o.z,tools=False); m=masks(s); u=s.um_per_px; n=int(62*o.k/u); disk=np.hypot(*np.mgrid[-n:n+1,-n:n+1])<=62*o.k/u; pale=big(frame((m['V']>60)&(m['sat']<.24)&(m['a'][...,0]>m['a'][...,2]*1.02)),60); t=big(nd.binary_opening(pale,disk)&(m['sat']<.15),int(42000*o.k**2/u/u)); z=o.zone; P=px_um(s,t)
        if len(P): P=P[(np.hypot(P[:,0]-z['x'],P[:,1]-z['y'])>z['r'])&(np.linalg.norm(P-o.tail,axis=1)>950*o.k)]
        return o.B(P) if len(P)*u*u>42000*o.k**2 else None
    def tract(o,ahead):
        """where the uterus ends (the dark spermathecae) and how the common oviduct runs on from there"""
        s,m,c=o.landmarks(o.x+ahead)
        if c is None: s,m,c=o.landmarks(o.x+ahead+250,3000)
        if c is None: raise RuntimeError('cannot find the spermathecae')
        pale=big(frame((m['V']>88)&(m['sat']<.27)),60); P=o.B(px_um(s,pale)); row=[]
        for x in np.arange(c[0]+20,c[0]+200,20):
            q=P[(P[:,0]>=x-10)&(P[:,0]<x+10)&(np.abs(P[:,1]-c[1])<120),1]
            if len(q)>3: row.append((x,np.median(q),np.ptp(np.percentile(q,[4,96]))))
        o.sperm=c; o.pic=(s,m); o.duct=np.array(row) if row else np.array([[c[0]+20,c[1],80],[c[0]+200,c[1],80]]); o.f=np.polyfit(o.duct[:,0],o.duct[:,1],1) if len(o.duct)>2 else np.array([0,c[1]]); return c
    def duct_y(o,x): return float(np.polyval(o.f,x))
    def duct_top(o,xs): z=[o.probe(o.W(x,o.duct_y(x))) for x in xs]; return float(np.median(z))
    def hold(o,force):
        """take the common oviduct between the pads just in front of the spermathecae while it is still taut"""
        c=o.sperm; top=o.duct_top([c[0]+70,c[0]+110,c[0]+150]); z=top-36*o.k; xt=c[0]+178; yaw=180+o.ang+float(np.clip(math.degrees(math.atan(o.f[0])),-25,25)); p=o.W(xt,o.duct_y(xt))
        o.rig.release('left',170*o.k); o.arm('left',p,1100,yaw,2500); o.arm('left',p,z+190,yaw,900); o.arm('left',p,z,yaw,250); o.st=(xt,o.duct_y(xt),z,yaw); return o.rig.grip('left',force)['gripped']
    def cut_neck(o):
        """cut the neck of the uterus just behind the spermathecae: egg and uterus stay with the tail, the whole oviduct with the ovaries"""
        s,m=o.pic; c=o.sperm; cut=np.array([c[0]-45,.5*(c[1]+o.duct_y(c[0]-45))]); top=o.probe(o.W(*cut)); o.rig.mount('right','scissors'); yaw=o.across(s,m,o.W(*cut)); o.slide(o.W(*cut),max(8,top-165*o.k),130*o.k,yaw); r=o.rig.cut('right',330*o.k); o.out(yaw); o.rig.park('right'); return r['cut_something']
    def tow(o,arm,end,z1,yaw,speed,limit=.6,lo=45,hi=135,step=240):
        """drag what is held toward `end`, slower when the load cell climbs"""
        a=o.rig.status()['arms'][arm]; p=np.array([a['x'],a['y']]); z0=a['z']; y0=a['yaw'] if arm=='left' else (a['yaw']+180)%360-180; L=np.linalg.norm(end-p); n=max(2,int(math.ceil(L/step))); v=speed
        for i in range(1,n+1):
            f=i/n; a=o.arm(arm,p+(end-p)*f,z0+(z1-z0)*f,y0+(yaw-y0)*f,v); o.tl.append((round(a['peak_pull_mN'],2),round(v)))
            if not a['gripping']: return False
            v=float(np.clip(v*np.clip(limit/max(a['peak_pull_mN'],.05),.6,1.35),lo,hi)) if o.hurry<2 else hi
        return True
    def let_go(o,arm):
        """open in small steps, so the pads do not slap what lies beside them"""
        for _ in range(4): g=o.rig.status()['arms'][arm]['gap_um']; o.rig.release(arm,float(min(600,g+42)))
    def carry(o,arm,speed=90):
        z=o.zone; a=o.rig.status()['arms'][arm]; p=np.array([a['x'],a['y']]); T=np.array([z['x'],z['y']])+np.array([420 if o.trips else -60,0]); u=(T-p)/np.linalg.norm(T-p); end=T+u*600*o.k; yaw=max(110,min(250,math.degrees(math.atan2(u[1],u[0]))%360)); o.trips+=1
        if not o.tow(arm,end,130,yaw,speed): return False
        a=math.radians(yaw); o.let_go(arm); o.arm(arm,end+np.array([math.cos(a),math.sin(a)])*450,530,yaw,500); o.rig.park(arm); return True
    def drop_tail(o,x,y):
        """take tail and gut out of the way, to the side the ovaries will not need"""
        a=o.rig.status()['arms']['left']; p=np.array([a['x'],a['y']]); q=o.W(x,y)
        for f in(.34,.67,1.0): o.arm('left',p+(q-p)*f,o.z,180+o.ang+(-25*f if y>0 else 25*f),180)
        o.tail=q; o.rig.release('left',330*o.k); a=o.rig.status()['arms']['left']; o.arm('left',q-o.d*600,a['z'],a['yaw'],500); o.rig.park('left')
    # ---- the wrong ways
    def deep_first(o):
        """no opening: the forceps go down through the belly onto an ovary, squeeze and pull"""
        for sy in(1,-1):
            p=o.W(-430,sy*185); top=o.probe(p); o.rig.release('left',420*o.k); o.arm('left',p,1200,180+o.ang,2500); o.arm('left',p,max(40,top-380*o.k),180+o.ang,300); o.rig.grip('left',8); o.arm('left',p-o.d*300,1300,180+o.ang,300); o.arm('left',(o.zone['x'],o.zone['y']),300,200,400); o.rig.release('left',300)
        o.rig.park('left'); return o
    def crush(o,ring):
        """a heavy hand: full force on the ovaries themselves"""
        m=masks(ring); P=px_um(ring,nd.binary_opening(frame((m['V']>90)&(m['sat']<.2)),iterations=8))
        for f in(.2,.35,.5,.65,.8):
            y=np.percentile(P[:,1],100*f); row=P[np.abs(P[:,1]-y)<60]
            for g in(.3,.7): x=np.percentile(row[:,0],100*g); o.rig.release('left',420); o.arm('left',(x,y),900,180,2500); o.arm('left',(x,y),70,180,400); o.rig.grip('left',12)
        o.rig.release('left',420); o.rig.park('left')
    # ---- reading the result
    def uterus(o):
        """a full-grown egg shows blue-white through the stretched wall; an empty uterus is a narrow pinkish tube"""
        s,m=o.pic; c=o.sperm; a=np.stack([nd.uniform_filter(m['a'][...,q],7) for q in range(3)],-1); V=a.max(2); sat=(V-a.min(2))/np.maximum(V,1); yy,xx=np.mgrid[:720,:960]; B=o.B(np.stack([s['center'][0]+(xx-480)*s.um_per_px,s['center'][1]-(yy-360)*s.um_per_px],-1)); u=(np.abs(B[...,1]-c[1])<130)&(B[...,0]<c[0]-25)&(B[...,0]>c[0]-420)&(V>95)&(sat<.22); o.share=float((u&(sat<.115)).sum()/max(1,u.sum())); return 'yes' if o.share>.2 else 'no'
    def slides(o):
        """centre on the ovaries in the drop and take them in both lights"""
        z=o.zone; s=o.look((z['x'],z['y']),3200,'drop',tools=False,focus_z=180); m=masks(s); p=big(nd.binary_opening(frame((m['V']>60)&(m['sat']<.24)),iterations=7),300); P=px_um(s,p); P=P[np.hypot(P[:,0]-z['x'],P[:,1]-z['y'])<z['r']-140] if len(P) else P; c=(P.min(0)+P.max(0))/2 if len(P) else np.array([z['x'],z['y']]); w=2000; return [o.look(c,w,'ring',tools=False,focus_z=240),o.look(c,w,'ring_low',tools=False,focus_z=110),o.look(c,w,'trans',light='transmitted',tools=False,focus_z=150)]
    def density(o,ring,trans):
        """Optical thickness in transmitted light. Yolky eggs take out blue and let red through, young chambers are grey: the total tells how
        much ovary there is, the colour tells how much of it is mature egg, also where eggs lie on top of each other."""
        ta=trans.array().astype(float)/255; ra=ring.array().astype(float); u=trans.um_per_px; k=o.k; H,W=720,960; yy,xx=np.mgrid[:H,:W]; b=ta/(1-.42*(((xx/W-.5)**2)+((yy/H-.5)**2)))[...,None]; disk=lambda r:(lambda n:np.hypot(*np.mgrid[-n:n+1,-n:n+1])<=r/u)(max(1,int(r/u)))
        V=ra.max(2); g=np.stack([nd.uniform_filter(ra[...,c],7) for c in range(3)],-1); sat=(g.max(2)-g.min(2))/np.maximum(g.max(2),1); emp=(V<55)&(b.min(2)>.8); A=np.c_[np.ones(emp.sum()),xx[emp]/W,yy[emp]/H]; bg=np.stack([np.tensordot(np.linalg.lstsq(A,b[...,c][emp],rcond=None)[0],np.stack([np.ones((H,W)),xx/W,yy/H]),1) for c in range(3)],-1)
        ab=(-1+np.sqrt(np.maximum(0,2*np.clip(bg/np.maximum(b,.02),.5,60)-1)))/1.15; ab=np.stack([nd.uniform_filter(ab[...,c],5) for c in range(3)],-1); pale=nd.binary_opening((V>60)&(sat<.24),iterations=1); pale[700:]=0; pale[:,:50]=0; thick=big(nd.binary_opening(pale,disk(62*k)),int(25000/u/u)); reg=nd.binary_dilation(thick,disk(45*k)); reg[:24]=0
        Q=(ab[...,2]-ab[...,0])/.09; T=ab[...,0]+.87*Q; odd=(ab[...,2]>2.45*ab[...,0]+.06)|(sat>.27)|(ab[...,0]>3.5); good=reg&~odd; f=reg.sum()/max(1,good.sum())*u*u/k**2/1e5; return float((T*good).sum()*f),float((Q*good).sum()*f),float(reg.sum()*u*u/k**2/1e6)
    def loosen(o,ring):
        """draw the needle slowly from the middle of the outer ovary outward, between its strings"""
        u=ring.um_per_px; m=masks(ring); n=int(70*o.k/u); disk=np.hypot(*np.mgrid[-n:n+1,-n:n+1])<=70*o.k/u; t=big(nd.binary_opening(frame((m['V']>60)&(m['sat']<.22)),disk),int(60000/u/u)); P=px_um(ring,t)
        if len(P)<200: return
        c=P.mean(0); wide=np.ptp(np.percentile(P[:,0],[3,97]))>430*o.k; right=P[P[:,0]>c[0]+40] if wide else P; lo,hi=np.percentile(right,[4,96],axis=0); o.rig.mount('right','needle')
        for f in(.5,):
            y=lo[1]+(hi[1]-lo[1])*f; row=right[np.abs(right[:,1]-y)<60]; x0=np.percentile(row[:,0],33); x1=np.percentile(row[:,0],98)+230; o.arm('right',(x0,y),900,0,2500); o.arm('right',(x0,y),150,0,60); o.arm('right',(x1,y),120,0,60); o.arm('right',(x1,y),900,0,900)
        o.rig.park('right')
    def read(o,ut):
        T,Q,A=o.tq; n=EGG[0]*T+EGG[1]*Q+EGG[2]; both=T>6.4 or T-.75*n>2.2;      # much tissue in all, or more young grey tissue than one ovary has
        n=int(round(min(max(n,1),10 if both else 5))); ids=lambda *t: [o.shots[k].id for k in t if k in o.shots]
        return dict(ovary_development=dict(answer='both_grown' if both else 'one_rudimentary',evidence=ids('ring','ring_low','trans')),uterine_egg=dict(answer=ut,evidence=ids('tract')),mature_eggs=dict(answer=n,evidence=ids('ring','ring_low','trans')))
EGG=(-5.59,6.67,0.0)   # eggs from optical thickness, calibrated on 15 practice flies
def _run(rig,o,slow=75,force=3.0,order='film',hurry=1.0,tease=True,accident=None,stop=None,**_):
    """order='film': tail and gut leave first, then the ovaries by their oviduct; 'together': everything leaves with the tail and is parted outside;
    'deep_first': straight for an ovary through the belly wall. hurry: factor on every speed. accident='after_slides': crushes the ovaries once they are photographed."""
    o.find(); o.zone=rig.status()['zones']['saline_drop']; o.trips=0; o.got=[]; sgn=1 if (np.array([o.zone['x'],o.zone['y']])-o.org)@o.e<0 else -1; o.debug=lambda: dict(got=o.got,tq=getattr(o,'tq',None),share=getattr(o,'share',None),load=[round(v,2) for v in o.load],tl=o.tl,st=getattr(o,'st',None)); o.load=[]; o.pin_thorax()
    if order=='deep_first': return o.deep_first()
    o.take_tip(force); o.x,o.ok,o.load=o.draw(1900,slow); x,o.ok,l=o.draw(400 if order=='film' else 900,100,x0=o.x); o.x=x; o.load+=l; o.tract(950); ut=o.uterus(); rig.findings=dict(uterine_egg=dict(answer=ut,evidence=[o.shots['tract'].id]))
    if order=='film':
        o.cut_neck(); o.drop_tail(o.x-1300,sgn*1500); o.got.append(o.fetch((o.sperm[0]+420,0)))
    else:                  # pin the tail, hold the oviduct while it is taut, cut the neck of the uterus
        p=o.W(o.x+230,-sgn*190); o.arm('right',p,1100,-15,2500); o.arm('right',p,o.z+430*o.k,-15,900); o.rig.pin('right'); o.rig.park('right'); o.tail=o.W(o.x+150); o.rig.release('left',330*o.k); o.arm('left',o.W(o.x-500),o.z,180+o.ang,500); o.hold(1.5); o.cut_neck(); a=rig.status()['arms']['left']; o.arm('left',np.array([a['x'],a['y']])+o.d*240*o.k,a['z']+70,a['yaw'],70)   # give the taut oviduct some slack before towing
        o.got.append('carried' if o.carry('left') else 'slipped on the way')
    for k in range(5 if hurry<2 else 0):     # look back: anything white still lying by the body is fetched too
        b=o.left_behind()
        if b is None: break
        o.got.append(o.fetch((np.percentile(b[:,0],5)+250,np.median(b[:,1])),lower=0 if o.got[-1]=='carried' else 22*(k%3)))
    L=o.slides(); o.tq=o.density(L[0],L[2]); rig.findings=o.read(ut)
    if accident=='after_slides': o.crush(L[0]); rig.condition='lost'; return o
    if tease: o.loosen(L[0])
    o.look((o.zone['x'],o.zone['y']),2600,'end',tools=False,focus_z=200); return o
def run(rig,hurry=1.0,**kw):
    rig.findings={}; rig.condition='intact'; o=Ops(rig,hurry); o.got=[]; o.load=[]
    try: return _run(rig,o,hurry=hurry,**kw)
    finally: rig.debug=o.debug() if hasattr(o,'debug') else None
CHECKS=dict(other_order=[dict(order='together')],bad_hands=[dict(hurry=4)],wrong_order=[dict(order='deep_first')],accident=[dict(accident='after_slides')])   # what check.py runs; see TASK-SPEC.md
if __name__=='__main__':
    from rig import Rig; r=Rig(); run(r); r.submit(r.findings,r.condition)
