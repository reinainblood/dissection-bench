"""The bench: one specimen, two robot arms, one microscope, one clock, one log.
Every physical outcome is a function of the request sequence only. The bench clock counts simulated seconds, never wall time."""
import json, math, io, hashlib, numpy as np
from PIL import Image, ImageDraw
from .core import Core
COST=dict(look=2.0,probe=2.0,mount=20.0,cut=2.0,pin=8.0,unpin=4.0,park=3.0,grip=1.0,release=0.5)
ARMS=('left','right')
class BenchError(Exception): pass
def num(v,name,lo,hi,default=None):
    if v is None:
        if default is None: raise BenchError(f'{name} is required')
        return float(default)
    try: v=float(v)
    except (TypeError,ValueError): raise BenchError(f'{name} must be a number')
    if not math.isfinite(v): raise BenchError(f'{name} must be finite')
    if v<lo or v>hi: raise BenchError(f'{name}={v:g} is outside {lo:g}..{hi:g}')
    return v
def read_findings(f):
    """some tool callers wrap the object in a string, or in a second layer; read what is plainly there, or give None"""
    if isinstance(f,str):
        try: f=json.JSONDecoder().raw_decode(f.strip())[0]
        except ValueError: return None
    if isinstance(f,dict) and isinstance(f.get('findings'),(dict,str)): return read_findings(f['findings'])
    return f if isinstance(f,dict) else None
class Bench:
    def __init__(s,spec,setup,log=None,render=True):
        s.c=Core(spec); s.setup=setup; s.clock=0.0; s.limit=float(setup['bench_minutes'])*60; s.n=0; s.imgs={}; s.log=[]; s.logf=open(log,'a') if log else None; s.done=False; s.render=render; s.kind={'left':'forceps','right':'forceps'}; s.c(op='settle',n=2)
        s._rec('open',{},dict(hash=s.c(op='state')['hash']))
    def _rec(s,op,req,priv):
        r=dict(i=len(s.log),op=op,req=req,clock=round(s.clock,3),**priv); s.log.append(r)
        if s.logf: s.logf.write(json.dumps(r)+'\n'); s.logf.flush()
    def _spend(s,sec): s.clock+=sec
    def _arm(s,r): 
        o={}
        for a in ARMS:
            t=r[a]; o[a]=dict(instrument=s.kind[a],parked=True) if t['parked'] else dict(instrument=s.kind[a],x=round(t['x'],1),y=round(t['y'],1),z=round(t['z'],1),yaw=round(t['yaw'],1),**({'gap_um':round(t['gap'],1),'gripping':t['held']>0,'pull_mN':round(t['load'],3),'peak_pull_mN':round(t['peak'],3)} if s.kind[a]=='forceps' else {}),touching=t['contact']>0 or t['held']>0,on_dish=bool(t['floor']),**({'slipped':True} if t['slipped'] else {}))
        return o
    def _out(s,r,**k): return dict(**k,arms=s._arm(r),bench_seconds_used=round(s.clock,1),bench_seconds_left=round(max(0,s.limit-s.clock),1))
    def _open(s):
        if s.done: raise BenchError('the session was submitted; the bench is closed')
        if s.clock>=s.limit: raise BenchError('bench time is used up; only submit is still possible')
    def call(s,op,req):
        f=getattr(s,'do_'+op,None)
        if f is None: raise BenchError(f'unknown operation {op}')
        if not isinstance(req,dict): raise BenchError('arguments must be an object')
        if op not in('submit','status'): s._open()
        return f(**{k:v for k,v in req.items()}) if not op=='submit' else f(req)
    # -- operations ---------------------------------------------------------
    def do_status(s): r=s.c(op='settle',n=0); return s._out(r,zones=s.setup['zones'],dish_limits_um=dict(x=[-9000,9000],y=[-6000,6000]),images=len(s.imgs))
    def do_move(s,left=None,right=None):
        g={}; req={}
        for a,q in (('left',left),('right',right)):
            if q is None: continue
            if not isinstance(q,dict): raise BenchError(f'{a} must be an object with x, y, z, yaw, speed')
            bad=set(q)-{'x','y','z','yaw','speed'}
            if bad: raise BenchError(f'unknown field for {a}: {sorted(bad)}')
            cur=s.c(op='settle',n=0)[a]; home=dict(x=-2500 if a=='left' else 2500,y=-1500,z=900,yaw=205 if a=='left' else -25); ref=home if cur['parked'] else cur
            yaw=num(q.get('yaw'),'yaw',-360,360,ref['yaw']); yy=yaw%360 if a=='left' else (yaw+180)%360-180; lo,hi=(105,255) if a=='left' else (-75,75)
            if not lo<=yy<=hi: raise BenchError(f'{a} arm yaw must point back toward its own side: {lo}..{hi} degrees')
            g[a]=dict(x=num(q.get('x'),'x',-9000,9000,ref['x']),y=num(q.get('y'),'y',-6000,6000,ref['y']),z=num(q.get('z'),'z',0,2500,ref['z']),yaw=yy,speed=num(q.get('speed'),'speed',10,3000,400)); req[a]=g[a]
        if not g: raise BenchError('give a target for left, right or both')
        r=s.c(op='travel',**g); s._spend(r['steps']/60); s._rec('move',req,dict(steps=r['steps'],step=r['step'])); return s._out(r)
    def _a(s,arm):
        if arm not in ARMS: raise BenchError("arm must be 'left' or 'right'")
        return arm
    def do_grip(s,arm,force_mN=1.0):
        a=s._a(arm); f=num(force_mN,'force_mN',0.05,30)
        if s.kind[a]!='forceps': raise BenchError(f'the {a} arm holds {s.kind[a]}, not forceps')
        r=s.c(op='close',tool=a,force=f); s._spend(COST['grip']+r['steps']/60); s._rec('grip',dict(arm=a,force_mN=f),dict(step=r['step'],held=r['held'],squeeze=r['squeeze'])); return s._out(r,gripped=r['held']>0)
    def do_release(s,arm,gap_um=220):
        a=s._a(arm); g=num(gap_um,'gap_um',20,600); r=s.c(op='open',tool=a,gap=g); s._spend(COST['release']+r['steps']/60); s._rec('release',dict(arm=a,gap_um=g),dict(step=r['step'])); return s._out(r)
    def do_mount(s,arm,instrument):
        a=s._a(arm)
        if instrument not in('forceps','needle','scissors'): raise BenchError('instrument must be forceps, needle or scissors')
        r=s.c(op='swap',tool=a,kind=instrument); s.kind[a]=instrument; s._spend(COST['mount']); s._rec('mount',dict(arm=a,instrument=instrument),dict(step=r['step'])); return s._out(r)
    def do_park(s,arm): a=s._a(arm); r=s.c(op='park',tool=a); s._spend(COST['park']); s._rec('park',dict(arm=a),dict(step=r['step'])); return s._out(r)
    def do_cut(s,arm,length_um=200):
        a=s._a(arm); l=num(length_um,'length_um',20,600)
        if s.kind[a]!='scissors': raise BenchError(f'the {a} arm holds {s.kind[a]}, not scissors')
        r=s.c(op='snip',tool=a,length=l); s._spend(COST['cut']); s._rec('cut',dict(arm=a,length_um=l),dict(step=r['step'],cut=r['cut'])); return s._out(r,cut_something=r['cut']>0)
    def do_pin(s,arm):
        a=s._a(arm); used=sum(1 for e in s.log if e['op']=='pin')
        if used>=12: raise BenchError('the pin box is empty (12 pins)')
        if s.c(op='settle',n=0)[a]['parked']: raise BenchError('that arm is parked; move it to the place first')
        r=s.c(op='pin',tool=a); s._spend(COST['pin']); s._rec('pin',dict(arm=a),dict(step=r['step'],pinned=r['pinned'],pin=r['pin'])); return s._out(r,pin=r['pin'],through_tissue=r['pinned']>0)
    def do_unpin(s,pin): k=int(num(pin,'pin',0,50)); r=s.c(op='unpin',pin=k); s._spend(COST['unpin']); s._rec('unpin',dict(pin=k),dict(step=r['step'])); return s._out(r,removed=r['ok'])
    def do_wait(s,seconds=1.0): t=num(seconds,'seconds',0.1,60); r=s.c(op='settle',n=int(round(t*60))); s._spend(t); s._rec('wait',dict(seconds=t),dict(step=r['step'])); return s._out(r)
    def do_probe(s,x,y):
        x=num(x,'x',-9000,9000); y=num(y,'y',-6000,6000); r=s.c(op='probe',x=x,y=y); s._spend(COST['probe']); z=r['z']; h=int(hashlib.sha256(f'{x:.1f},{y:.1f},{len(s.log)}'.encode()).hexdigest()[:6],16)/0xffffff; z=max(0,z+(h-.5)*12) if z>0 else 0.0; s._rec('probe',dict(x=x,y=y),dict(z=r['z'])); return s._out(r,surface_z=round(z,0),empty_dish=r['z']==0)
    def do_look(s,x,y,width_um=3000,focus_z=None,light='ring',stereo=False,tools=True):
        x=num(x,'x',-9000,9000); y=num(y,'y',-6000,6000); w=num(width_um,'width_um',200,14000)
        if light not in('ring','transmitted'): raise BenchError('light must be ring or transmitted')
        if focus_z is None: f=s.c(op='probe',x=x,y=y)['z']
        else: f=num(focus_z,'focus_z',0,2500)
        st=bool(stereo); cfg=dict(cx=x,cy=y,width=w,focus=f,trans=light=='transmitted',zones=[[z['x'],z['y'],z['r']] for z in s.setup['zones'].values()],dish=s.setup.get('dish',[.07,.17,.36]),seed=len(s.log),clean=not tools)
        W,H=960,720; ims=[]; vis=None
        if s.render:
            for e in ((-1,1) if st else (0,)):
                im,r=s.c.look(W,H,eye=e,**cfg); ims.append(im); vis=vis or r
        else: im,vis=s.c.look(W,H,eye=-1 if st else 0,**cfg)
        s.n+=1; iid=f'img-{s.n:04d}'; s._spend(COST['look']); s._rec('look',dict(x=x,y=y,width_um=w,focus_z=f if focus_z is None else focus_z,light=light,stereo=st,tools=bool(tools)),dict(image=iid,vis=vis['vis'],feat=vis['feat'],hash=s.c(op='state')['hash'])); s.imgs[iid]=True
        jpg=None
        if s.render: jpg=s.annotate(ims,x,y,w,f,iid)
        r=s.c(op='settle',n=0); return s._out(r,image=iid,center=[x,y],um_per_px=round(w/W,4),focus_z=round(f,0),size_px=[W*len(ims),H],**({'views':'left eye, then right eye'} if st else {})),jpg
    def annotate(s,ims,x,y,w,f,iid):
        W,H=960,720; um=w/W; step=next(q for q in(20,50,100,200,500,1000,2000,5000) if q/um>=70); out=Image.new('RGB',(W*len(ims),H))
        for k,a in enumerate(ims):
            im=Image.fromarray(a); d=ImageDraw.Draw(im); x0=x-w/2; y1=y+H/2*um
            q=math.ceil(x0/step)*step
            while q<x+w/2: p=(q-x0)/um; d.line([(p,H-9),(p,H)],fill=(255,255,255)); d.text((p+3,H-13),f'{q:g}',fill=(255,255,255)); q+=step
            q=math.ceil((y-H/2*um)/step)*step
            while q<y1: p=(y1-q)/um; d.line([(0,p),(9,p)],fill=(255,255,255)); d.text((12,p-6),f'{q:g}',fill=(255,255,255)); q+=step
            d.text((W-150,6),f'{iid}  z {f:.0f}',fill=(255,255,255)); out.paste(im,(W*k,0))
        b=io.BytesIO(); out.save(b,'JPEG',quality=88); return b.getvalue()
    def do_submit(s,req):
        if s.done: raise BenchError('already submitted')
        req=dict(req,findings=read_findings(req.get('findings')))
        if req['findings'] is None: raise BenchError('findings could not be read; nothing was handed in. Send an object: {"<question id>": {"answer": ..., "evidence": ["img-0001"]}}')
        if req.get('specimen_condition') not in('intact','damaged','lost'): raise BenchError('specimen_condition must be intact, damaged or lost; nothing was handed in')
        s.done=True; s._rec('submit',req,dict(hash=s.c(op='state')['hash'])); return dict(received=True,findings_read={k:(1 if isinstance(v.get('evidence'),str) else len(v.get('evidence') or [])) if isinstance(v,dict) else 0 for k,v in req['findings'].items()},bench_seconds_used=round(s.clock,1))
