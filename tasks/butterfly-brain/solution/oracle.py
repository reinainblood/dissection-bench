"""Reference oracle for the butterfly head: the film's procedure, closed loop on pictures, probes and arm readings only."""
import math, numpy as np
from scipy import ndimage as nd
XR,AX,RY,CZ=335.,565.,485.,368.      # rim plane, depth and half height of an eye, height of its middle, for a head of average size, um
def tissue(l):
    """label each pixel by colour ratio, which shading does not change much"""
    a=nd.uniform_filter(l.array().astype(float),(3,3,1)); R,G,B=a[...,0],a[...,1],a[...,2]; r=np.maximum(R,1); g,b=G/r,B/r; lit=R>24
    fg=lit&(g<1.12); m=dict(retina=fg&(g<.57),brown=fg&(g>=.57)&(g<.80),cuticle=fg&(g>=.84)&(b<.80),brain=fg&(g>=.90)&(b>=.82)&(b<.985)&(R>60),tube=fg&(b>=.99)&(R>120),dark=(a.max(2)<52)&(g<1.25)&(a.max(2)>6)); 
    for q in m.values(): q[704:]=False; q[:, :16]=False; q[:16,800:]=False
    return m,a
class Head:
    """a frame fixed to the specimen, in units of an average head: x to its right eye, y toward the antennae"""
    def __init__(s,rig):
        s.r=rig; l=rig.look(0,0,width_um=7000,tools=False); s.fit(l); l=rig.look(*s.c,width_um=3200*s.S,tools=False); s.fit(l); s.first=l
    def fit(s,l):
        m,_=tissue(l); c=nd.binary_opening(m['cuticle'],iterations=2); lab,n=nd.label(c); sz=nd.sum(c,lab,range(1,n+1)); k=np.argsort(-np.asarray(sz))[:2]; P=[]
        for q in k: y,x=np.nonzero(lab==q+1); X,Y=l.to_um(x,y); P.append((X.mean(),Y.mean()))
        P=np.array(sorted(P)); d=P[1]-P[0]; sep=np.hypot(*d); s.d=d/sep; s.e=np.array([-s.d[1],s.d[0]]); s.S=sep/1209.; s.c=P.mean(0); s.ang=math.degrees(math.atan2(s.d[1],s.d[0]))
    def W(s,x,y): p=s.c+s.S*(x*s.d+y*s.e); return float(p[0]),float(p[1])
    def L(s,X,Y): u=np.asarray(X)-s.c[0]; v=np.asarray(Y)-s.c[1]; return (u*s.d[0]+v*s.d[1])/s.S,(u*s.e[0]+v*s.e[1])/s.S
    def yaw(s,arm,a):
        a+=s.ang; return float(np.clip(a%360,105,255)) if arm=='left' else float(np.clip((a+180)%360-180,-75,75))
    def mv(s,arm,x,y,z,yaw,v=400): X,Y=s.W(x,y); return s.r.move(**{arm:dict(x=X,y=Y,z=max(0,z*s.S),yaw=s.yaw(arm,yaw),speed=float(np.clip(v,10,3000)))})
    def up(s,arm,z=1400,v=2000):
        t=s.r.status()['arms'][arm]
        if not t.get('parked'): s.r.move(**{arm:dict(x=t['x'],y=t['y'],z=z,yaw=t['yaw'],speed=v)})
    def back(s,arm,d=450,v=90):
        """withdraw along the instrument's own axis, so nothing lying on it is dragged up"""
        t=s.r.status()['arms'][arm]; a=math.radians(t['yaw']); c=math.cos(math.radians(42)); s.r.move(**{arm:dict(x=t['x']+d*c*math.cos(a),y=t['y']+d*c*math.sin(a),z=t['z']+d*math.sin(math.radians(42)),yaw=t['yaw'],speed=v)})
    def z(s,x,y): return s.r.probe(*s.W(x,y))['surface_z']/s.S
    def look(s,x,y,w,**k): return s.r.look(*s.W(x,y),width_um=w*s.S,tools=False,**k)
    def seen(s,l,name,box=None,reach=None):
        """local coordinates of every pixel of one tissue inside a box (x0,x1,y0,y1), and the area of one pixel; with `reach`, only patches that come within that distance of the middle"""
        m,_=tissue(l); m=m[name] if isinstance(name,str) else np.any([m[q] for q in name],0); m=nd.binary_opening(m,iterations=1)
        if reach:
            lab,n=nd.label(m); y,x=np.nonzero(m); X,Y=s.L(*l.to_um(x,y)); near=np.full(n+1,1e9); np.minimum.at(near,lab[y,x],np.hypot(X,Y*.6)); m=m&(near<reach)[lab]
        y,x=np.nonzero(m); X,Y=l.to_um(x,y); X,Y=s.L(X,Y)
        if box: k=(X>box[0])&(X<box[1])&(Y>box[2])&(Y<box[3]); X,Y=X[k],Y[k]
        return X,Y,(l.um_per_px/s.S)**2
def brain_map(rig,h,at,w=2500):
    """outline of the bare brain in the drop: axis pointing to its right lobe, width profile, dark spot"""
    l=rig.look(*at,width_um=3200*h.S,tools=False); m,_=tissue(l); b=nd.binary_opening(m['brain']|m['tube'],iterations=2); lab,n=nd.label(b)
    if not n: return None
    k=np.argmax(nd.sum(b,lab,range(1,n+1)))+1; y,x=np.nonzero(lab==k); X,Y=l.to_um(x,y); c=(float((X.min()+X.max())/2),float((Y.min()+Y.max())/2)); p=rig.probe(*c)['surface_z']; l=rig.look(*c,width_um=w*h.S,focus_z=max(60,p-70*h.S),tools=False); m,a=tissue(l)
    b=nd.binary_closing(nd.binary_opening(m['brain']|m['tube'],iterations=2),iterations=4); lab,n=nd.label(b); k=np.argmax(nd.sum(b,lab,range(1,n+1)))+1; b=nd.binary_fill_holes(lab==k); y,x=np.nonzero(b); X,Y=l.to_um(x,y); P=np.c_[X,Y]; c=P.mean(0); w_,v=np.linalg.eigh(np.cov((P-c).T)); d=v[:,1]; d=d if d@h.d>0 else -d; e=np.array([-d[1],d[0]])
    u=((P-c)@d)/h.S; t=((P-c)@e)/h.S; mid=(u.min()+u.max())/2; u-=mid; H=u.max(); wd=lambda lo,hi: np.percentile(t[(u>=lo)&(u<hi)],99.7)-np.percentile(t[(u>=lo)&(u<hi)],.3)
    bins=np.arange(-H,H-39,20); W=np.array([wd(q,q+40) for q in bins]); L=max(W[bins<-.45*H]); R=max(W[bins>.45*H]); C=W[(bins>-60)&(bins<40)].mean()
    at_=None; ds=(a.max(2)<62)&nd.binary_erosion(b,iterations=10); lab,n=nd.label(nd.binary_opening(ds,iterations=2)); spot=None
    if n:
        sz=nd.sum(ds,lab,range(1,n+1)); q=int(np.argmax(sz))+1
        if sz[q-1]*(l.um_per_px/h.S)**2>2200: yy,xx=np.nonzero(lab==q); at_=tuple(map(float,l.to_um(xx.mean(),yy.mean()))); U=((np.array(l.to_um(xx.mean(),yy.mean()))-c)@d)/h.S-mid; spot='central_brain' if abs(U)<.46*H else ('optic_lobe_left' if U<0 else 'optic_lobe_right')
    return dict(look=l,ratio=(L+R)/2/C,spot=spot,at=at_,L=L,R=R,C=C,H=H)
OTHER=dict(left='right',right='left'); SIDE=dict(left=-1,right=1)
END=('tubes','report','lift')
ORDERS=dict(film=('antennae','window','cuticle_left','cuticle_right','retina_left','retina_right')+END,     # the order in the film
    eyes_first=('antennae','cuticle_right','cuticle_left','window','retina_right','retina_left')+END)         # both eyes peeled while the head is still closed
def run(rig,order='film',speed=1.0,grip=1.0,deeper=0.0,wrong=None,hold_head=True):
    h=Head(rig); snap=getattr(rig,'snap',None) or (lambda *a:None); rig.findings={}; rig.condition='intact'; st=dict(dump=0); V=speed
    def carry(arm,what=''):
        s_=SIDE[arm]; k=st['dump']; st['dump']+=1; s=h; t=rig.status()['arms'][arm]; rig.move(**{arm:dict(x=t['x'],y=t['y'],z=min(1300,t['z']+420),yaw=t['yaw'],speed=280*V)}); X,Y=s_*(2000+260*(k%4)),1300+240*(k//4%4); rig.move(**{arm:dict(x=X,y=Y,z=450,yaw=t['yaw'],speed=380*V)}); rig.release(arm,240); rig.move(**{arm:dict(x=X,y=Y,z=1100,yaw=t['yaw'],speed=2000)})
    def grab(arm,x,y,dep,f,yaw,gap=220,z0=None,v=80):
        z0=h.z(x,y) if z0 is None else z0
        if z0<60: return z0,False
        a=math.radians(yaw); rig.release(arm,gap); h.mv(arm,x+260*math.cos(a),y+260*math.sin(a),1450,yaw,3000); h.mv(arm,x+50*math.cos(a),y+50*math.sin(a),z0+60,yaw,700); h.mv(arm,x,y,max(20,z0-dep-deeper),yaw,v*V); return z0,rig.grip(arm,min(30,f*grip))['gripped']
    def hold(arm):
        if not hold_head: return
        yaw=240 if arm=='left' else -60; a=math.radians(yaw); u=(math.cos(a),math.sin(a)); rig.release(arm,150); h.mv(arm,u[0]*500,-415+u[1]*500,1250,yaw,3000); h.mv(arm,u[0]*130,-415+u[1]*130,CZ+170,yaw,900); h.mv(arm,0,-415,CZ+64,yaw,150); rig.grip(arm,8)
    def antennae():
        for arm in ('left','right'):
            s_=SIDE[arm]; hold(OTHER[arm]); l=h.look(0,800,2600); X,Y,_=h.seen(l,('brown',),(-1300,1300,760,900)); k=X*s_>60
            if k.sum()<4: continue
            x,y=float(np.median(X[k])),float(np.median(Y[k])); z0=h.z(x,y); yaw=205 if s_<0 else -25; z0,g=grab(arm,x,y,14,5,yaw,gap=200,z0=z0 if z0>60 else 290); a=math.radians(90-25*s_)   # jaws across the thread, pull along it
            for q in (200,700): h.mv(arm,x+q*math.cos(a),y+q*math.sin(a),z0+q*.3,yaw,130*V)
            carry(arm); snap('antenna '+arm); h.up(OTHER[arm]); rig.release(OTHER[arm])
    def window():
        hold('left'); n=0
        for k in range(9):
            l=h.look(0,0,1500); X,Y,a=h.seen(l,('brown',),(-285,285,-300,300))
            if len(X)*a<16000: break
            # the plate still covering the brain: brown and high
            c=np.array([(x,y,np.hypot(X-x,Y-y).min()) for x in range(-210,211,70) for y in range(-240,241,60)]); c=c[c[:,2]<14]; c=c[np.argsort(np.hypot(c[:,0],c[:,1]+30))]; done=True
            for x,y,_ in c[:14]:
                z0=h.z(x,y)
                if z0>CZ+165: done=False; break
            if done: break
            _,g=grab('right',x,y,28,5,-35,gap=240,z0=z0)
            if g:
                for q in (120,420): h.mv('right',x,y,z0+q,-35,90*V)
                carry('right'); n+=1; snap(f'window {n}')
        h.up('right')
    def clear(side):
        """a piece dropped on top of the eye has to go before the eye can be worked on"""
        arm=side; s_=SIDE[side]; yaw=0 if s_>0 else 180
        for k in range(2):
            X,Y,a=h.seen(h.look(s_*600,0,1900),'brown',(min(s_*430,s_*1050),max(s_*430,s_*1050),-560,560))
            if len(X)*a<9000: return
            j=np.argmin(np.hypot(X-np.median(X),Y-np.median(Y))); z0,g=grab(arm,float(X[j]),float(Y[j]),22,4,yaw)
            if g: h.mv(arm,float(X[j]),float(Y[j]),z0+200,yaw,150*V); carry(arm); snap(f'cleared {side}')
    def eye_cuticle(side):
        arm=side; s_=SIDE[side]; hold(OTHER[arm]); more=0; yaw=0 if s_>0 else 180; tried=[]; clear(side)
        for k in range(10):
            l=h.look(s_*600,0,1900); X,Y,a=h.seen(l,'cuticle',(min(s_*300,s_*1400),max(s_*300,s_*1400),-620,620),860); area=len(X)*a
            if area<14000: break
            P=np.c_[X,Y]; best=None
            for rad,need in ((45,.75),(30,.62),(19,.55)):       # a broad patch first, then the narrow strips left along the sides
                for g0 in [(s_*u,v) for u in range(360,1000,40 if rad<45 else 60) for v in range(-480,481,40 if rad<45 else 60)]:
                    fill=(np.hypot(P[:,0]-g0[0],P[:,1]-g0[1])<rad).sum()*a/(np.pi*rad**2)
                    if fill<need: continue
                    sc=abs(abs(g0[0])-720)+.8*abs(g0[1])+sum(400 for t in tried if np.hypot(g0[0]-t[0],g0[1]-t[1])<60)
                    if best is None or sc<best[0]: best=(sc,*g0)
                if best: break
            if best is None: break
            _,x,y=best; tried.append((x,y)); z0,g=grab(arm,x,y,26+more,7,yaw); more=0 if g else more+10
            if not g: tried.pop(); continue
            for q in (250,650,1150): r=h.mv(arm,x+s_*q,y,z0-24+min(q*.35,320),yaw,95*V)
            carry(arm); snap(f'cuticle {side} {k}')
        h.up(arm); return
    def retina(side):
        arm=side; s_=SIDE[side]; hold(OTHER[arm]); rig.park(arm); rig.mount(arm,'needle'); yaw=-75 if s_>0 else 255; box=(min(s_*320,s_*1500),max(s_*320,s_*1500),-620,620)
        for k,y in enumerate((200,-200,330,-330,60,-100)):
            l=h.look(s_*600,0,1900); X,Y,a=h.seen(l,'retina',box,700); band=np.abs(Y-y)<45
            if band.sum()*a<9000: continue
            xs=s_*X[band]; x0=max(395.,np.percentile(xs,2)-10); pts=[]
            for x in np.arange(x0,950,90):
                z=h.z(s_*x,y)
                if z>170: pts.append((x,z))
            if len(pts)<2: continue
            dep=55+deeper; x,z=pts[0]; h.mv(arm,s_*(x-25),y,1300,yaw,3000); h.mv(arm,s_*(x-25),y,z-dep,yaw,300*V)
            for x,z in pts: h.mv(arm,s_*x,y,z-dep,yaw,150*V)
            h.mv(arm,s_*(pts[-1][0]+260),y,max(60,pts[-1][1]-dep-100),yaw,150*V); h.up(arm); snap(f'scrape {side} {y}')
            X2,Y2,a=h.seen(h.look(s_*600,0,1900),'retina',(min(s_*320,s_*640),max(s_*320,s_*640),-300,300))
            if len(X2)*a<30000: break
        rig.mount(arm,'forceps'); yaw=0 if s_>0 else 180
        for k in range(4):
            l=h.look(s_*700,0,2200); X,Y,a=h.seen(l,'retina',(min(s_*330,s_*1500),max(s_*330,s_*1500),-700,700),760)
            if len(X)*a<26000: break
            o=s_*X; far=o>np.percentile(o,88); x=float(np.percentile(o[far],40)); near=np.abs(o-x)<40; y=float(np.median(Y[near])); j=np.argmin(np.hypot(o-x,Y-y)); x,y=float(o[j]),float(Y[j])
            z0,g=grab(arm,s_*x,y,25,2.5,yaw)
            if g:
                for q in (300,900): h.mv(arm,s_*(x+q),y,z0+min(q*.3,250),yaw,100*V)
                carry(arm); snap(f'flake {side} {k}')
        h.up(arm)
    def leftovers(side):
        """a last look at the eye: any cuticle or retina still reaching the lobe is taken off before the brain is moved"""
        s_=SIDE[side]; l=h.look(s_*650,0,2000); X,Y,a=h.seen(l,'cuticle',(min(s_*300,s_*1400),max(s_*300,s_*1400),-620,620),860)
        if len(X)*a>14000: rig.park(side); eye_cuticle(side)
    def pigment(side):
        """colour of the retina, read before anything touches it"""
        s_=SIDE[side]; l=h.look(s_*560,0,1500); m,a=tissue(l); q=nd.binary_erosion(m['retina'],iterations=3)
        if q.sum()<4000: return
        c=a[q].sum(0); rig.findings[side+'_eye_pigment']=dict(answer='orange' if c[2]/c[0]<.25 else 'maroon',evidence=[l.id])
    def tubes():
        """silvery air tubes lying on the brain: pick each one up by itself"""
        hold('left'); bad=[]
        for k in range(8):
            l=h.look(0,0,1300); m,_=tissue(l); t=nd.binary_opening(m['tube'],iterations=1); lab,n=nd.label(nd.binary_dilation(t,iterations=3)); a=(l.um_per_px/h.S)**2; best=None
            for q in range(1,n+1):
                y,x=np.nonzero((lab==q)&t)
                if len(x)*a<500: continue
                X,Y=h.L(*l.to_um(x,y)); j=np.argmin(np.hypot(X-X.mean(),Y-Y.mean())); p=(float(X[j]),float(Y[j]))
                if abs(p[0])<420 and abs(p[1])<330 and all(np.hypot(p[0]-b[0],p[1]-b[1])>45 for b in bad) and (best is None or len(x)>best[0]): best=(len(x),*p)
            if best is None: break
            _,x,y=best; bad.append((x,y)); z0,g=grab('right',x,y,5,.5,-40,gap=110)
            if g:
                h.mv('right',x,y,z0+160,-40,70*V); carry('right'); snap(f'tube {k}')
        h.up('right')
    def lift(force=1.5):
        """hold the empty capsule back, raise the brain out of it, set it down in the clean drop; if it slips on the way, go back for it"""
        z=rig.status()['zones']['clean_drop']; zx,zy=h.L(z['x'],z['y'])
        def blob():
            """middle of the biggest white thing on the dish"""
            l=rig.look(z['x']/2,z['y']/2,width_um=6400,tools=False); m,_=tissue(l); b=nd.binary_closing(nd.binary_opening(m['brain']|m['tube'],iterations=1),iterations=2); lab,n=nd.label(b)
            if not n: return None
            k=int(np.argmax(nd.sum(b,lab,range(1,n+1))))+1; y,x=np.nonzero(lab==k); X,Y=h.L(*l.to_um(x,y)); return float(X.mean()),float(Y.mean())
        hold('left'); l=h.look(0,0,1500); X,Y,_=h.seen(l,'brain',(-230,230,-330,330)); x,y=(float(np.median(X)),float(np.median(Y))) if len(X) else (0.,0.)
        for k in range(5):
            z0,g=grab('right',x,y,100,force,-30,gap=300)
            for q in (120,420,650): r=h.mv('right',x,y,z0-100+q,-30,40*V)
            if r['arms']['right']['gripping']:
                for q in (.25,.5,.75,1.): r=h.mv('right',x+(zx-x)*q,y+(zy-y)*q,z0+550,-30,80*V)
                r=h.mv('right',zx,zy,CZ+60,-30,60*V)
            rig.release('right',240); h.back('right'); h.up('right'); p=blob()
            if p is None or np.hypot(p[0]-zx,p[1]-zy)*h.S<z['r']-700: break
            x,y=p
            if np.hypot(x,y)>700: rig.release('left')
        rig.park('right'); rig.park('left'); rig.wait(1); snap('in the drop')
    def report():
        q=brain_map(rig,h,h.W(0,0))
        if not q: return
        close=[rig.look(*q['at'],width_um=1000*h.S,tools=False).id] if q['spot'] else []       # a close picture, focused on the spot itself
        rig.findings['nodule']=dict(answer=q['spot'] or 'none',evidence=close+[q['look'].id]); rig.findings['lobe_ratio']=dict(answer=round(float(q['ratio']),2),evidence=[q['look'].id]); snap('measured '+' '.join(f'{k} {q[k]:.0f}' for k in 'LRCH'))
    def accident():
        """a careless shortcut: splitting the capsule down the middle with scissors while the brain is still in it"""
        rig.park('left'); rig.park('right'); rig.mount('right','scissors'); ya=h.yaw('right',-75); u=np.array([math.cos(math.radians(ya)),math.sin(math.radians(ya))]); c=h.c
        def to(q,z,v): p=c+u*q*h.S; rig.move(right=dict(x=float(p[0]),y=float(p[1]),z=z*h.S,yaw=ya,speed=v))
        to(1150,700,3000); to(1150,90,900)
        for q in (60,-190,-440): to(q,90,350); rig.cut('right',600)
        to(1150,90,500); rig.park('right'); h.look(0,0,2600); rig.condition='lost'; snap('accident')
    act=dict(antennae=antennae,window=window,tubes=tubes,lift=lift,report=report,accident=accident)
    for q in SIDE: act['cuticle_'+q]=lambda q=q:(eye_cuticle(q),pigment(q)); act['retina_'+q]=lambda q=q:(retina(q),leftovers(q))
    todo=ORDERS[order] if isinstance(order,str) else order
    if wrong=='brain_first': todo=('window','lift')
    if wrong=='accident': todo=('antennae','window','cuticle_left','cuticle_right','accident')
    for f in todo: act[f]()
    return h
CHECKS=dict(other_order=[dict(order='eyes_first')],bad_hands=[dict(speed=5,grip=3,deeper=60)],wrong_order=[dict(wrong='brain_first')],accident=[dict(wrong='accident')])   # what check.py runs; see TASK-SPEC.md
if __name__=='__main__':
    from rig import Rig; r=Rig(); run(r); r.submit(getattr(r,'findings',{}),getattr(r,'condition','intact'))
