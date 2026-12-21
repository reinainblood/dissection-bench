"""Reference oracle for the larval fillet: the film's procedure, closed loop on pictures, probe heights and arm readings only."""
import math, numpy as np
from scipy import ndimage as nd
NOM=3770.0        # snout to spiracle tips of a standard third-instar larva, um; everything below is in this animal's own frame: x from tail (+) to head (-)
SEG=dict(A2=(-630,-300),A3=(-300,30),A4=(30,360),A5=(360,690))
class Larva:
    def __init__(s,rig):
        """find the animal: brightness gives the outline, the orange spiracles give the tail"""
        s.rig=rig; l=rig.look(0,0,width_um=8000,tools=False); a=l.array().astype(float); a[704:]=0; a[:,:46]=0; a[:20,800:]=0; S=a.sum(2); m=nd.binary_opening(S>150,iterations=2); lab,n=nd.label(m); m=lab==(1+np.argmax(nd.sum(m,lab,range(1,n+1))))
        y,x=np.nonzero(m); P=np.array(l.to_um(x,y)).T; c=P.mean(0); d=np.linalg.eigh(np.cov((P-c).T))[1][:,1]; o=(a[...,0]>120)&(a[...,0]-a[...,2]>90); o&=nd.binary_dilation(m,iterations=6); oy,ox=np.nonzero(o); tail=np.array(l.to_um(ox,oy)).T.mean(0); d=d if (tail-c)@d>0 else -d
        e=np.array([-d[1],d[0]]); t=(P-c)@d; q=(P-c)@e; bins=np.arange(t.min()+250,t.max()-250,60); mid=[(b,.5*(q[(t>=b)&(t<b+60)].min()+q[(t>=b)&(t<b+60)].max())) for b in bins]; b=np.array(mid); sl,ic=np.polyfit(b[:,0]+30,b[:,1],1); d2=d+sl*e; d2/=np.linalg.norm(d2); c=c+ic*e
        al=np.r_[P,np.array(l.to_um(ox,oy)).T]; t=(al-c)@d2; s.k=(t.max()-t.min())/NOM; s.d=d2; s.e=np.array([-d2[1],d2[0]]); s.o=c+d2*(t.min()+1850*s.k); s.ang=math.degrees(math.atan2(d2[1],d2[0])); s.first=l.id
    def W(s,x,y): p=s.o+s.d*(x*s.k)+s.e*(y*s.k); return float(np.clip(p[0],-8990,8990)),float(np.clip(p[1],-5990,5990))
    def z(s,x,y): return s.rig.probe(*s.W(x,y))['surface_z']
    def mv(s,arm,x,y,z,yaw,speed):
        yy=yaw+s.ang; yy=min(255,max(105,yy%360)) if arm=='left' else min(75,max(-75,(yy+180)%360-180)); p=s.W(x,y); return s.rig.move(**{arm:dict(x=p[0],y=p[1],z=float(max(0,z)),yaw=yy,speed=speed)})
    def view(s,x,w,light='ring',y=0):
        """a picture turned into the animal's frame; returns (image, um per px in nominal units, id)"""
        l=s.rig.look(*s.W(x,y),width_um=w*s.k,light=light,tools=False); a=l.array().astype(float); bg=np.median(a[30:60,60:900],(0,1)); a[704:]=bg; a[:,:46]=bg; a[:20,800:]=bg; u=w/960; r=math.radians(s.ang); X,Y=np.meshgrid((np.arange(960)-480)*1.0,-(np.arange(720)-360)*1.0); px=480+X*math.cos(r)-Y*math.sin(r); py=360-(X*math.sin(r)+Y*math.cos(r)); return np.stack([nd.map_coordinates(a[...,q],[py,px],order=1,mode='constant',cval=float(bg[q])) for q in range(3)],-1),u,l.id
def hue(a): return (a[...,0]-a[...,2])/(a.sum(2)+1)
def trunk(a,u,cx,sy,x0=1500,x1=100,start=(60,190)):
    """the air tube of one flap, traced as one line from the tail forward (dynamic programming on a 'narrow, white' score)"""
    b=nd.gaussian_filter(a,(1.2,2.5,0)); S=b.sum(2); w=max(3,int(round(26/u))); rb=hue(b); warm=nd.uniform_filter1d(rb,max(5,int(160/u)),axis=0); g=np.clip((S-np.maximum(np.roll(S,w,0),np.roll(S,-w,0)))/90,-.6,1.5)+np.clip((warm-rb)*25,-1,1.5); y=-(np.arange(a.shape[0])-360)*u*sy; g=np.minimum(g,1)+.3*np.minimum(np.abs(y),700)[:,None]/300
    H=len(y); cs=np.arange(int(480+(x0-cx)/u),int(480+(x1-cx)/u),1 if x1>x0 else -1); ok=np.where((y>60)&(y<900),0,-1e6); v=np.where((y>start[0])&(y<start[1]),g[:,cs[0]],-1e6); B=[]
    for c in cs[1:]: t=np.stack([np.roll(v,d)-(0,.10,.45)[abs(d)] for d in range(-2,3)]); i=t.argmax(0); v=t.max(0)+g[:,c]+ok; B.append(i)
    j=int(v.argmax()); out=[j]
    for i in B[::-1]: j=(j-(i[j]-2))%H; out.append(j)
    return (cs-480)*u+cx,sy*y[np.array(out[::-1])]
def blob(m,u,most=30000):
    """area of the largest separate patch, in um2, leaving out anything too big to be what we look for"""
    lab,n=nd.label(m); return max([0]+[q*u*u for q in nd.sum(m,lab,range(1,n+1)) if q*u*u<most])
THR=19.0
def gap_score(a,u,cx=30,win=110,al=.5):
    """how much warmer and brighter each half-segment's belly is than the same strip in the neighbouring segments (creases run on from segment to segment, a missing muscle does not)"""
    b=nd.gaussian_filter(a,(1,1,0)); S=b.sum(2)/3; rb=hue(b); X=lambda x:int(480+(x-cx)/u); y=-(np.arange(720)-360)*u; V={}; n=max(3,int(win/u)); P={k:(np.median(rb[:,X(p+115):X(q-45)],1),np.percentile(S[:,X(p+115):X(q-45)],30,axis=1)) for k,(p,q) in SEG.items()}
    for k in P:
        O=[P[j] for j in P if j!=k]; dw=P[k][0]-np.median([o[0] for o in O],0); ds=P[k][1]-np.median([o[1] for o in O],0); z=1000*nd.uniform_filter1d(np.clip(dw,-.02,.03),n)+al*nd.uniform_filter1d(np.clip(ds,-20,30),n)
        for sd in (1,-1): V[f"{k}_{'right' if sd>0 else 'left'}"]=float(z[(y*sd>25)&(y*sd<250)].max())
    return V
def run(rig,order='film',speed=1.0,force=1.2,depth=110,stab=False,accident=False,verbose=False):
    rig.debug=[]; say=lambda *a:(rig.debug.append(' '.join(str(q) for q in a)),print(*a) if verbose else None); L=Larva(rig); rig.findings={}; rig.condition='intact'; F=rig.findings; say('scale',round(L.k,3),'angle',round(L.ang,1)); v=lambda s: float(min(3000,max(10,s*speed)))
    # ---- pins through both ends
    def pin(x,y,tries=((0,0),(0,-45),(40,-20),(-40,-20),(0,-90))):
        for dx,dy in tries:
            yy=y+(dy if y>0 else -dy if y<0 else 0); z=L.z(x+dx,yy)
            if z<=0: continue
            L.mv('right',x+dx,yy,z+600,0,3000); L.mv('right',x+dx,yy,z+60,0,900); r=rig.pin('right'); L.mv('right',x+dx,yy,1000,0,2500)
            if r['through_tissue']: return True
        return False
    ends=[(-1640,0),(1690,0)]
    for x,y in (ends if order=='film' else ends[::-1]): pin(x,y)
    if stab:      # impatience of another kind: straight through the skin for the gut
        rig.release('left',260); z=L.z(200,0); L.mv('left',200,0,z+300,105,3000); L.mv('left',200,0,90,105,800); r=rig.grip('left',4.0); L.mv('left',200,400,900,105,900); L.mv('left',200,3000,900,105,1500); rig.release('left'); rig.park('left')
    # ---- the cut, from beside the tail pin forward, lower blade just under the skin
    xs=np.arange(1600,-1471,-270); top=[L.z(x,0) for x in xs]; rig.mount('right','scissors'); zz=[max(5,t-depth*L.k) for t in top]; L.mv('right',xs[0]+500,0,1200,0,3000); L.mv('right',xs[0]+500,0,zz[0],0,1800)
    for x,z in zip(xs,zz): L.mv('right',x,0,z,0,v(260)); r=rig.cut('right',min(600,432*L.k))
    say('cut',r['cut_something']); L.mv('right',xs[-1]+250,0,1100,0,600); rig.mount('right','forceps')
    # ---- corners: take the cut edge, carry it out and down, pin it
    laid=set()
    def tube(x,sy):
        """where the air tube of this flap runs now, at body position x"""
        if x<0: a,u,i=L.view(-550,2400); X,Y=trunk(a,u,-550,sy,-1300,0)
        else: a,u,i=L.view(650,2400); X,Y=trunk(a,u,650,sy)
        return float(np.median(Y[np.abs(X-x)<60]))
    def flap(x0,sy):
        yw=(105 if sy>0 else 255)-L.ang; out=880
        for n_try,dx in enumerate((0,140,-120,60)):
            x=x0+dx; t=tube(x,sy)
            if n_try and abs(t)>430:      # it already lies over, only the pin is missing
                ok=any(pin(x0+d,sy*(abs(t)+q)) for q in (120,70) for d in (0,90)); say('   pin only',round(t),ok)
                if ok: laid.add((x0,sy)); return True
            e=sy*25 if not laid and not n_try else t-sy*(120 if x>0 and laid else 165); g=e+sy*30; hs=lambda: max(L.z(x+d,g+sy*25) for d in(-40,40)); z=hs()
            for q in range(5):      # a low reading means the tip would go into the open body: move out until it meets the wall
                if z>.55*np.interp(x,xs[::-1],top[::-1]): break
                g+=sy*45; z=hs()
            say('flap',x,sy,'tube',round(t),'edge',round(e),'z',z)
            rig.release('left',400*L.k); L.mv('left',x,g,z+300,yw,3000); r=L.mv('left',x,g,z-50,yw,300); r=rig.grip('left',force); zt=z+15; n=6; ok=r['gripped']; p=[]
            for q in range(n if ok else 0):
                f=(q+1)/n; r=L.mv('left',x0+dx*(1-f),g+(sy*out-g)*f,40+(zt-40)*math.sqrt(max(0,1-f**3)),yw,v(150)); w=r['arms']['left']; p.append(w['pull_mN'])
                if not w['gripping'] or (q>=4 and w['pull_mN']<.04): ok=False; break
            say('   pull',p,ok); ok=ok and pin(x0,sy*(out-70)); rig.release('left',160); L.mv('left',x0,sy*(out+500),900,yw,1200)
            if ok and abs(tube(x0,sy))>500: laid.add((x0,sy)); return True
        return False
    def check():
        """look once more at every corner; one that has crept back gets another pin"""
        for x,sy in ((-600,1),(-600,-1),(650,-1),(650,1)):
            t=tube(x,sy)
            if abs(t)<500: say('   corner crept back',x,sy,round(t)); flap(x,sy)
    # ---- emptying: pluck what is opaque off the glassy sheet
    def organs(a,u):
        S=nd.gaussian_filter(a.sum(2),1); rb=hue(nd.gaussian_filter(a,(1,1,0))); X,Y=np.meshgrid((np.arange(960)-480)*u,-(np.arange(720)-360)*u); inside=(np.abs(X)<1500)&(np.abs(Y)<860); gut=nd.binary_opening((rb>.107)&(S>110)&inside&(X<1250)&(X>-1200),iterations=2); fat=nd.binary_opening((S>130)&(rb>.064)&(rb<.104)&inside&(X>-1200)&(X<1400),iterations=3); return gut,fat,X,Y
    def pluck(kind,f):
        a,u,i=L.view(0,4600); gut,fat,X,Y=organs(a,u); m=gut if kind=='gut' else fat; um2=m.sum()*u*u; say(kind,round(um2))
        if um2<(60000 if kind=='gut' else 50000): return False
        D=nd.distance_transform_edt(m); D=nd.gaussian_filter(D,3)
        if kind=='gut': D=D*(np.abs(X)<700)+.01*D
        j=np.unravel_index(D.argmax(),D.shape); x,y=float(X[j]),float(Y[j]); sy=1 if y>0 else -1
        z=L.z(x,y); yw=(105 if sy>0 else 255)-L.ang; far=4200 if kind=='gut' else 2700; rig.release('left',260*L.k); L.mv('left',x,y,z+400,yw,3000); L.mv('left',x,y,max(60,z-50),yw,300); r=rig.grip('left',f); r=L.mv('left',x,y,z+450,yw,v(400)); r=L.mv('left',x-200,sy*far,z+450,yw,v(400)); say('   at',round(x),round(y),z,'held' if r['arms']['left']['gripping'] else 'lost'); rig.release('left',260); L.mv('left',x-200,sy*far,1200,yw,1500); return True
    def take_gut():
        for q in range(4):
            if not pluck('gut',.4): return
        L.tied=True      # four plucks and still in view: something holds it
    def free_gut():
        """the gut lies beside the sheet but hangs on by its front end: take it close to the head, where the tether is short, and draw it off"""
        for q in range(3):
            a,u,i=L.view(0,4600); rb=hue(nd.gaussian_filter(a,(1,1,0))); X,Y=np.meshgrid((np.arange(960)-480)*u,-(np.arange(720)-360)*u); m=nd.binary_opening((rb>.107)&(a.sum(2)>110)&(np.abs(Y)<1400)&(X>-1400)&(X<1000),iterations=2); lab,n=nd.label(nd.binary_dilation(m,iterations=3))
            if m.sum()*u*u<60000: return
            m&=lab==(1+int(np.argmax(nd.sum(m,lab,range(1,n+1))))); D=nd.distance_transform_edt(m)*(X<np.percentile(X[m],22)); j=np.unravel_index(D.argmax(),D.shape); x,y=float(X[j]),float(Y[j]); sy=1 if y>0 else -1; z=L.z(x,y); yw=(105 if sy>0 else 255)-L.ang
            rig.release('left',260*L.k); L.mv('left',x,y,z+400,yw,3000); L.mv('left',x,y,max(60,z-50),yw,300); rig.grip('left',.6); L.mv('left',x,y,z+300,yw,v(300)); r=L.mv('left',x+400,sy*4600,z+300,yw,v(300)); say('freeing gut at',round(x),round(y),z,r['arms']['left']['gripping']); rig.release('left',260); L.mv('left',x+400,sy*4600,1200,yw,1500)
    # ---- what the pictures say
    def read_sex():
        ids=[];best=0
        for sy in(1,-1):
            a,u,i=L.view(535,1700,y=sy*330); X,Y=np.meshgrid((np.arange(960)-480)*u,-(np.arange(720)-360)*u); S=nd.gaussian_filter(a.sum(2),1.5); rb=hue(nd.gaussian_filter(a,(1.5,1.5,0))); m=nd.binary_opening(nd.binary_closing((rb<-.014)&(S>110)&(np.abs(X)<330),iterations=3),iterations=3); lab,n=nd.label(m)
            for q in range(1,n+1):
                w=lab==q; A=w.sum()*u*u; ring=nd.binary_dilation(w,iterations=12)&~nd.binary_dilation(w,iterations=3); lit=((rb[ring]>.06)&(rb[ring]<.11)).mean(); yy,xx=np.nonzero(w); long=max(np.ptp(xx),np.ptp(yy))*u; thin=A/max(1,long*long)
                if A>700 and lit>.3 and thin>.2: ids.append((A,long,i,(535+float(X[w].mean()),sy*330+float(Y[w].mean())))); best=max(best,long); say('   gonad?',round(A),round(long),round(lit,2),i)
        ids.sort(key=lambda q:-q[0]); F['sex']=dict(answer='male' if best>95 else 'female',evidence=[i for _,_,i,_ in ids[:2]])
        for A,long,i,(x,y) in ids[:2]: F['sex']['evidence'].append(L.view(x,800,y=y)[2])      # close up, focused on the thing itself
        F['sex']['evidence']=F['sex']['evidence'][::-1]; say('sex',F['sex'])
    def read_wasp(final):
        a,u,i=L.view(950,1500); X,Y=np.meshgrid((np.arange(960)-480)*u+950,-(np.arange(720)-360)*u); S=nd.gaussian_filter(a.sum(2),1.5); rb=hue(nd.gaussian_filter(a,(1.5,1.5,0))); box=(np.abs(Y)<230)&(X>700)&(X<1230); A=lambda m: blob(nd.binary_opening(m&box,iterations=4),u)
        dark=A((S<105)&(rb>.05)); pale=A((S>400)&(rb<.048)); say('wasp dark',round(dark),'pale',round(pale),i); 
        if dark>3500: F['wasp']=dict(answer='melanised_capsule',evidence=[i])
        elif pale>4500: F['wasp']=dict(answer='live_egg',evidence=[i])
        elif final and 'wasp' not in F: b,u,j=L.view(1000,1500,'transmitted'); F['wasp']=dict(answer='none',evidence=[j,i])
    def read_fibres():
        """where a muscle is gone only skin is left: a warm, bright window beside the belly midline, segment by segment. The dark denticle belt of each segment shows where the midline runs."""
        a,u,i=L.view(30,2600,'transmitted'); V=gap_score(a,u); say('fibres',{k:round(x,1) for k,x in V.items()}); best=max(V,key=V.get); F['missing_fibres']=dict(answer=best if V[best]>THR else 'none',evidence=[i])
    if order=='film':
        for c in ((-600,1),(-600,-1),(650,-1),(650,1)): flap(*c)
        check(); take_gut(); read_sex(); read_wasp(False)
    elif order=='empty_early':      # tail pinned first, gut out before the last corners
        for c in ((-600,-1),(-600,1)): flap(*c)
        take_gut()
        for c in ((650,1),(650,-1)): flap(*c)
        check(); read_sex(); read_wasp(False)
    if accident:      # a slip of the scissors after the first pictures
        rig.mount('right','scissors'); L.mv('right',1900,-120,900,0,3000); L.mv('right',1900,-120,6,0,900); 
        for x in np.arange(1500,-1300,-400): L.mv('right',x,-120,6,0,900); rig.cut('right',600)
        rig.condition='lost'; return L
    for q in range(9):
        if not pluck('fat',.4): break
    if getattr(L,'tied',False): free_gut()
    if 'wasp' not in F: read_wasp(True)
    read_fibres(); rig.park('left'); rig.park('right'); rig.final=L.view(0,4600)[2]; return L
CHECKS=dict(other_order=[dict(order='empty_early')],bad_hands=[dict(speed=5,force=8),dict(speed=3)],wrong_order=[dict(stab=True)],accident=[dict(accident=True)])   # what check.py runs; see TASK-SPEC.md
if __name__=='__main__':
    from rig import Rig; r=Rig(); run(r); r.submit(getattr(r,'findings',{}),getattr(r,'condition','intact'))
