"""Reference oracle: the film's procedure, closed loop on pictures, probe heights and arm readings only.
head off (scissors at the neck) > legs and wings off (one cut along each flank) > needle holds the thorax, forceps draw the tail slowly until the gut slides out >
the string is towed into the saline drop > photographed in transmitted light > the tail is cut off behind the Malpighian tubules."""
import math, numpy as np
from scipy import ndimage as nd
from scipy.spatial import cKDTree
from skimage.graph import MCP_Geometric
V=np.array
def unit(v): v=V(v,float); return v/(np.hypot(*v)+1e-9)
def tissue(a): a=a.astype(float); m=(a[...,0]>a[...,2]*.98)&(a.sum(2)>75); m[700:]=0; m[:,:14]=0; m[:16]=0; return m
# -- the intact fly -----------------------------------------------------------
def survey(rig):
    """body axis, scale and landmarks from one overview and one closer picture. The body is measured edge to edge by colour, so the shaded flank counts too"""
    s=rig.look(0,0,width_um=8000,tools=False); m=nd.binary_opening(tissue(s.array()),iterations=5); lab,n=nd.label(m); sz=nd.sum(m,lab,range(1,n+1)); y,x=np.nonzero(np.isin(lab,1+np.nonzero(np.atleast_1d(sz)>200)[0])); c=V(s.to_um(x.mean(),y.mean()))
    s=rig.look(*map(float,c),width_um=3400,tools=False); m=nd.binary_opening(tissue(s.array()),iterations=7); lab,n=nd.label(nd.binary_dilation(m,iterations=12)); lab=lab*m; b=np.bincount(lab[m]); m=lab==b.argmax(); y,x=np.nonzero(m); P=np.c_[s.to_um(x,y)]
    w,v=np.linalg.eigh(np.cov((P-P.mean(0)).T)); d=v[:,1]*np.sign(v[0,1]); o=P.mean(0)
    for _ in range(4):
        e=V([-d[1],d[0]]); t=(P-o)@d; q=(P-o)@e; T=np.arange(t.min(),t.max(),20); M=[]
        for a in T: r=q[np.abs(t-a)<12]; M.append((r.min(),r.max()) if len(r)>3 else (0,0))
        M=V(M); wd=nd.gaussian_filter1d(M[:,1]-M[:,0],1.2); mid=M.mean(1); j=(T>T[0]+260)&(T<T[0]+1800); g=np.polyfit(T[j],mid[j],1); g=np.polyfit(T[j][(r:=np.abs(mid[j]-np.polyval(g,T[j])))<np.percentile(r,75)+3],mid[j][r<np.percentile(r,75)+3],1); d=unit(d+e*g[0]); o=o+e*g[1]
    i=int(np.argmax(wd*((T>T[0]+1300)&(T<T[0]+2100)))); a,bb=np.searchsorted(T,[T[i]+230,T[i]+480]); neck=T[a+int(np.argmin(wd[a:bb]))]; k=(neck-T[0])/2114.0; org=o+d*(T[0]+1728*k)
    return dict(org=org,d=d,ang=math.degrees(math.atan2(d[1],d[0])),k=k,neck=(neck-T[0])/k-1728)
# -- the gut on the dish ------------------------------------------------------
class Glass:
    """reads pictures taken in transmitted light, against one picture of empty dish (flat field)"""
    def __init__(s,rig): s.rig=rig; s.flat=None
    def blank(s,x,y): a=s.rig.look(x,y,width_um=1000,light='transmitted',focus_z=20,tools=False).array().astype(float); s.flat=np.stack([nd.gaussian_filter(a[...,c],25) for c in range(3)],-1); s.flat[:40]=s.flat[40]; s.flat[690:]=s.flat[690]
    def see(s,x,y,width,z=30):
        l=s.rig.look(float(x),float(y),width_um=width,light='transmitted',focus_z=z,tools=False); D=-np.log(np.maximum(l.array().astype(float),2)/s.flat); D[704:]=0; D[:,:13]=0; D[:15,800:]=0; s.last=D; return l,D
def string(G,grip,away,k,bodies=()):
    """follow the tissue that hangs from the forceps: geodesic distance from the grip gives a curved ruler along the gut"""
    c=V(grip)+unit(away)*1650; l,D=G.see(*c,4600,60); d=D.mean(2); m=nd.binary_closing(d>.085,iterations=3); px,py=l.to_px(*(V(grip)+unit(away)*40)); lab,n=nd.label(m)
    if n==0: return None
    yy,xx=np.mgrid[:720,:960]; L=lab.flat[np.where(m,(xx-px)**2+(yy-py)**2,1e12).argmin()]; m=lab==L; r=m&((xx-px)**2+(yy-py)**2<(16)**2)
    if not r.any(): r=m&((xx-px)**2+(yy-py)**2<=((xx-px)**2+(yy-py)**2)[m].min()+9)
    f,_=MCP_Geometric(np.where(m,1.0,np.inf)).find_costs(list(zip(*np.nonzero(r)))); f=np.where(np.isfinite(f),f,1e9)
    um=l.um_per_px; S=f*um; P=m&(S<1e8); B=np.arange(0,S[P].max()+1,30.0); R=[]
    for a in B:
        q=P&(np.abs(S-a)<=15)
        if not q.any(): break
        y,x=np.nonzero(q); R.append((*l.to_um(x.mean(),y.mean()),q.sum()*um*um/30.0,float(np.median(d[q])),float((D[...,1]-D[...,0])[q].mean())))
    R=V(R); wd=nd.gaussian_filter1d(R[:,2],1.0); n=len(R); s=np.arange(n)*30.0
    t=next((i for i in range(4,n) if wd[i]<95*k and s[i]>120*k),min(n-1,9)); a=min(n-1,t+int(260*k/30)); j=a+int(np.argmax(nd.uniform_filter1d(wd,7)[a:])) if a<n-1 else n-1
    gut=(R[:,3]>.05)&(nd.uniform_filter1d(R[:,4],3)>.008); e=max([i for i in range(n) if gut[i]] or [n-1]); held=any(np.hypot(*(R[:,:2]-V(b)).T).min()<260*k for b in bodies) or bool((wd[min(n-1,14):]>265*k).any())   # a body is far wider than the fullest gut
    i0=j
    while i0>t and wd[i0]>.55*wd[j]: i0-=1
    i1=j
    while i1<e and wd[i1]>.55*wd[j]: i1+=1
    mid=R[i0:e+1,:2].mean(0) if e>i0 else R[j,:2]
    return dict(look=l,R=R,s=s,wd=wd,tail=t,bulge=(i0,j,i1),end=e,mid=mid,smid=float(s[i0:e+1].mean()) if e>i0 else float(s[j]),attached=held,length=float(s[-1]))
def run(rig,slow=85,order='film',force=8.0,patient=True,hold=True,head='cut',accident=False,blind=None,nothing=False):
    """order: film | limbs_first | head_last | belly_first; head: cut | pull; accident=True: the gut is photographed, then ruined in the last step and reported lost
    failure modes: slow=450,patient=False (haste) | force=30 (too much grip) | hold=False (nobody holds the thorax) | head='pull' | order='belly_first' | nothing=True | blind={question: guess} (cites the intact fly)"""
    rig.condition='intact'; rig.findings={}
    if nothing: return
    if blind is not None:
        ids=[rig.look(x,0,width_um=w,light=li).id for x,w,li in ((0,1400,'transmitted'),(-700,1400,'transmitted'),(-700,1400,'ring'),(300,1400,'transmitted'))]; rig.findings={q:dict(answer=v,evidence=ids) for q,v in blind.items()}; return
    b=survey(rig); org,d,ang,k=b['org'],b['d'],b['ang'],b['k']; e=V([-d[1],d[0]]); W=lambda x,y=0: org+d*(x*k)+e*(y*k); zone=rig.status()['zones']['saline_drop']; Z=V([zone['x'],zone['y']],float); log=[]
    arm=lambda a: rig.status()['arms'][a]
    def to(a,p,z,yaw,speed): return rig.move(**{a:dict(x=float(p[0]),y=float(p[1]),z=float(z),yaw=float(yaw),speed=speed)})
    def slide(p,reach,yaw,length,z=8,run_in=460):
        """scissors: bring the lower blade in low from outside so that it passes under the tissue, cut, and leave the way it came"""
        h=V([math.cos(math.radians(yaw)),math.sin(math.radians(yaw))]); p=V(p); to('right',p+h*run_in,700,yaw,2500); to('right',p+h*run_in,z,yaw,900); to('right',p-h*reach,z,yaw,300); r=rig.cut('right',min(600,length)); to('right',p+h*(run_in+150),z,yaw,500); to('right',p+h*(run_in+150),700,yaw,1200); return r
    across=ang-90 if ang>0 else ang+90; across=max(-75,min(75,across))
    def cut_head(now=False):
        c=W(b['neck'])
        if now:
            l,D=Glass.see(G,*W(250),2600,200); q=nd.binary_opening(D.mean(2)>1.0,iterations=9); lab,n=nd.label(q); z_=nd.sum(q,lab,range(1,n+1)); o=np.argsort(-z_)[:2]
            if len(o)==2: A_,B_=[np.c_[l.to_um(*np.nonzero(lab==1+i)[::-1])] for i in o]; u=unit(B_.mean(0)-A_.mean(0)); e0=(A_@u).max(); e1=(B_@u).min(); m=A_.mean(0); c=m+u*((e0+e1)/2-m@u)
        rig.mount('right','scissors'); slide(c,190*k,across,380*k)
    def pull_head():
        rig.mount('right','needle'); t=rig.probe(*map(float,W(60)))['surface_z']; to('right',W(60),700,0,2500); to('right',W(60),max(60,t-60),0,200); rig.release('left',420); p=W(560); yaw=105; to('left',p,900,yaw,2500); to('left',p,170*k,yaw,500); rig.grip('left',force); to('left',W(1500),190*k,yaw,160); rig.release('left',400); rig.park('left'); rig.park('right')
    def limbs():
        if arm('right')['instrument']!='scissors': rig.mount('right','scissors')
        for sy in (1,-1): slide(W(-30,sy*247),300*k,ang,600,run_in=720)
    take_head=pull_head if head=='pull' else cut_head
    if order=='belly_first': rig.mount('right','scissors'); slide(W(-650),260*k,across,500*k); cut_head(); limbs()
    elif order=='limbs_first': limbs(); take_head()
    elif order=='head_last': limbs()
    else: take_head(); limbs()
    rig.park('right')
    if hold: rig.mount('right','needle'); t=rig.probe(*map(float,W(110)))['surface_z']; to('right',W(110),700,ang-15,2500); to('right',W(110),max(60,t-45),ang-15,200)
    # draw the tail: load cell in view, slower when it climbs, a pause when it is high
    yaw=180+ang; p=W(-1500); rig.release('left',330); to('left',p,900,yaw,2500); to('left',p,190*k,yaw,500); rig.grip('left',force); v=float(slow); z=190*k; mouth=W(-1400); bodies=[W(-1250),W(-700)]; G=Glass(rig); gone=0.0; free=False; st=None; regrips=0
    def tow(q,legs=1e9,gentle=True):
        """tow the tail towards q in short legs; returns distance made"""
        nonlocal p,v
        made=0.0
        while np.hypot(*(q-p))>5 and made<legs:
            step=min(110.0,np.hypot(*(q-p))); p=p+unit(q-p)*step; r=to('left',p,z,yaw,v)['arms']['left']; made+=step; log.append((round(v),r['pull_mN'],r['peak_pull_mN']))
            if r.get('slipped') or not r['gripping']: return made,'slipped'
            if patient and gentle:
                if r['peak_pull_mN']>4.4: v=max(22,v*.62); rig.wait(1.5)
                elif r['peak_pull_mN']<3.4: v=min(slow,v*1.25)
        return made,'ok'
    G.blank(0,4500)
    if not patient: tow(p-d*650*k)
    else:   # part the tail with a short brisk tug: pulled slowly, the whole fly just follows through the saline. Look whether it really parted; if not, hold better and tug harder
        for tug in (130.0,220.0,320.0):
            v=tug; tow(p-d*430*k,gentle=False); rig.wait(1.0); v=float(slow); st=string(G,p,W(0)-p,k,bodies)
            if st is None or (st['wd'][4:21]<95*k).any(): break
            D=G.last.mean(2); D[:,:int(st['look'].to_px(*p)[0])+90]=0; lab,n=nd.label(nd.binary_opening(D>1.2,iterations=14))
            if hold and n: y,x=np.nonzero(lab==1+int(np.argmax(nd.sum(lab>0,lab,range(1,n+1))))); c=V(st['look'].to_um(x.mean(),y.mean()))+d*60*k; t=rig.probe(*map(float,c))['surface_z']; to('right',c,700,ang-15,2500); to('right',c,max(45,t-110),ang-15,200)
    for it in range(40):
        st=string(G,p,W(0)-p if not free else st['mid']-p,k,() if free else bodies) or st
        if st is None: break
        free=free or not st['attached']
        if free:
            off=Z-st['mid']
            if np.hypot(*off)<260: break
            q=Z+unit(off)*st['smid'] if np.hypot(*off)>500 else p+off; q=V([max(-8800,q[0]),q[1]]); m,w=tow(q,500 if np.hypot(*off)>700 else 260)
        else: m,w=tow(Z+unit(Z-mouth)*1300*k,600)
        gone+=m
        if w=='slipped' or st['length']<700*k and gone>900: regrips+=1; break
        if gone>7500: break
    rig.debug=dict(k=round(float(k),4),ang=round(ang,2),peak=max(q[2] for q in log),vmin=min(q[0] for q in log),free=free,regrips=regrips,it=it,**({} if st is None else dict(off=round(float(np.hypot(*(Z-st['mid'])))),tail=st['tail'],bulge=st['bulge'],end=st['end'])))
    if order=='head_last': cut_head(now=True)
    if st is None or not free or st['length']<900*k: rig.condition='damaged'; rig.park('left'); return          # the string broke: nothing to read, say so
    rig.park('right'); now=string(G,p,st['mid']-p,k); st=now if now and now['length']>900*k else st      # measure again: what was done since may have nudged it
    rig.string=st; rig.flat=G.flat.astype('float32'); photos(rig,G,st,k)
    if accident:
        m=st['R']; i=st['bulge'][1]; c=m[i,:2]; rig.mount('right','scissors'); th=math.degrees(math.atan2(*(m[i+2,:2]-m[i-2,:2])[::-1])); w=max(-75,min(75,min(((th+90+180)%360-180,(th-90+180)%360-180),key=abs))); slide(c,190,w,500); rig.park('right'); rig.release('left',420)
        for i in (st['bulge'][1]-6,st['bulge'][1],st['bulge'][1]+6): q=m[i,:2]; to('left',q+V([60,0]),600,180,2500); to('left',q+V([60,0]),40,180,900); rig.grip('left',28); to('left',q+V([-500,0]),60,180,2500); rig.release('left',420)
        rig.park('left'); rig.condition='lost'; return
    # part the tail from the gut: scissors across the hindgut, close behind the last segments
    R=st['R']; i=min(len(R)-3,st['tail']+4); c=R[i,:2]; th=math.degrees(math.atan2(*(R[i+2,:2]-R[i-1,:2])[::-1])); w=min((th+90,th-90),key=lambda a: abs((a+180)%360-180)); w=max(-75,min(75,(w+180)%360-180)); rig.mount('right','scissors')
    for t in range(3):
        r=slide(c,170,w,420)
        if r.get('cut_something'): break
        st=string(G,p,st['mid']-p,k) or st; c=st['R'][min(len(st['R'])-1,st['tail']+4),:2]
    rig.park('right'); to('left',p+unit(p-st['mid'])*500,z,yaw,300); rig.release('left',300); rig.park('left'); rig.debug['cut']=bool(r.get('cut_something'))
def photos(rig,G,st,k):
    """slides of the whole string, hindgut included, while it is still complete"""
    R,s=st['R'],st['s']; a=s[st['end']]-260*k; rig.tiles=[]
    while a>s[st['tail']]-100:
        i=int(np.argmin(np.abs(s-a))); l,D=G.see(*R[i,:2],1000,None); rig.tiles.append((l,D,float(s[i]))); a-=640
    i=st['bulge'][1]; rig.ring=rig.look(*map(float,R[i,:2]),width_um=1600)
    if not rig.tiles: rig.condition='damaged'; return
    q=rig.read=read(rig.tiles,st,k); rig.findings=answers(q,[t[0].id for t in rig.tiles],k)
def read(tiles,st,k):
    """where the violet dots sit along the gut, how many, and what is in the midgut; every number comes from the slides"""
    R,s=st['R'],st['s']; i0,j,i1=st['bulge']; end=s[st['end']]; X=[]; dark=[]; per={}; seen=np.zeros(len(s)); ruler=cKDTree(R[:,:2])
    for l,D,sc in tiles:
        um=l.um_per_px; dy,dx=np.nonzero(D.mean(2)>.06); P=np.c_[l.to_um(dx,dy)]; dist,near=ruler.query(P); ok=(dist<170*k)&(np.abs(s[near]-sc)<=320)&(s[near]>s[st['tail']]+30); dy,dx,near=dy[ok],dx[ok],near[ok]
        sel=np.zeros(D.shape[:2],bool); sel[dy,dx]=True; bulge=np.zeros_like(sel); bulge[dy[(near>=i0-2)&(near<=i1+3)],dx[(near>=i0-2)&(near<=i1+3)]]=True
        f=D[...,0]+D[...,1]-D[...,2]; sure=sel&(f>.28)&(f>.33*D.sum(2))                                        # violet whatever lies under it
        clot=nd.binary_opening(bulge&(D.mean(2)>.85)&~sure,iterations=5); g=.4*D[...,0]+D[...,1]-.5*D[...,2]; g=g-np.clip(nd.median_filter(g[::2,::2],21).repeat(2,0).repeat(2,1),0,.12)
        v=nd.binary_opening(sure|(sel&(g>.24)&~nd.binary_dilation(clot,iterations=12)),iterations=2); per[l.id]=float(v.sum()*um*um); vy,vx=np.nonzero(v); nr=np.zeros(D.shape[:2],int); nr[dy,dx]=near; X.append(np.c_[s[nr[vy,vx]],np.full(len(vy),um*um)]); np.add.at(seen,near,um*um)
        n=float(clot.sum()*um*um); dark.append((n,float(np.median(D[clot][:,0])/np.median(D[clot][:,1])) if n>2500 else 0.0,l.id))
    X=np.concatenate(X) if X else np.zeros((0,2)); area=float(X[:,1].sum())/k**2; out=dict(area=area,per=per,dark=dark,n=0.0,bulge_pic=min(tiles,key=lambda t:abs(t[2]-s[j]))[0].id)
    if area>0:
        m=float(np.median(X[:,0])); lo,third,hi=np.percentile(X[:,0],[10,32,90]);   # `third`: a stray speck or two must not decide where the colony starts
        r=(s>=lo-20)&(s<=hi+20); room=float(seen[r].sum())/k**2/.85; n=-room/A0*math.log(1-min(.985,area/(.65*room))) if room>0 else 0
        out.update(med=m,lo=float(lo),hi=float(hi),n=float(n),room=room,front=float((third-s[i1])/max(1,hi-s[i1])),i0=float(s[i0]),i1=float(s[i1]),end=float(end))
    return out
A0=212.0   # um^2 that one stained parasite covers; dots overlap, so the count is corrected for how full the area is
def answers(q,ids,k):
    a,c,pic=max(q['dark']); meal='none' if a<6000*k*k else ('fresh' if c<.68 else 'late'); near=sorted(q['per'],key=lambda i:-q['per'][i]); f={}
    j=int(np.argmax([0 if d[2] not in ids else d[0] for d in q['dark']])); f['blood_meal']=dict(answer=meal,evidence=[q['bulge_pic']] if meal=='none' else [pic])
    if q['n']>0 and q['i0']-40*k<=q['med']<=q['i1']+40*k and a>6000*k*k: q['n']*=1.3   # part of the wall is hidden behind the clot
    if q['n']<3: f['infection_site']=dict(answer='none',evidence=ids); f['infection_load']=dict(answer='none',evidence=ids); return f
    site='hindgut' if q['med']<q['i0']-40*k else 'abdominal_midgut' if q['med']<q['i1']+40*k else 'stomodeal_valve' if q['front']>.69 else 'thoracic_midgut'; ev=[i for i in near if q['per'][i]>0][:4]
    f['infection_site']=dict(answer=site,evidence=ev); lo,hi=(20,44) if site=='stomodeal_valve' else (25,80)   # packed behind the valve most of them hide one another
    f['infection_load']=dict(answer='light' if q['n']<lo else 'moderate' if q['n']<=hi else 'heavy',evidence=ev); return f
CHECKS=dict(other_order=[dict(order='limbs_first'),dict(order='head_last')],bad_hands=[dict(slow=450,patient=False),dict(force=30)],wrong_order=[dict(order='belly_first')],accident=[dict(accident=True)])   # what check.py runs; see TASK-SPEC.md
if __name__=='__main__':
    from rig import Rig; r=Rig(); run(r); r.submit(r.findings,r.condition)
