"""Film a recorded session: same engine, same requests, a camera that follows the work. Writes an mp4 and a timeline that ties every request to a video time."""
import json, os, subprocess, sys, threading
here=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,here); os.environ.setdefault('RIGCORE','/tmp/rigbuild/release/rigcore')
from rig.bench import Bench
from rig.grade import Tissue
def film(spec,setup,log,out,every=8,fps=30,w=1280,h=960,still=26,crf=22,verify=True):
    b=Bench(spec,setup,render=False); b.limit=1e12; fifo=out+'.fifo'; os.path.exists(fifo) and os.remove(fifo); os.mkfifo(fifo)
    ff=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r',str(fps),'-i',fifo,'-c:v','libx264','-preset','medium','-crf',str(crf),'-pix_fmt','yuv420p','-movflags','+faststart',out])
    Z=[[z['x'],z['y'],z['r']] for z in setup['zones'].values()]; first=next((e for e in log if e['op']=='look'),None); q=first['req'] if first else dict(x=0,y=0,width_um=5000)
    b.c(op='film',path=fifo,every=every,w=w,h=h,zones=Z,dish=setup.get('dish',[.07,.17,.36]),cx=0,cy=0,width=6500,focus=200,ghost=190); b.c(op='hold',frames=20); tl=[]; n=20
    for e in log:
        if e['op'] in('open',): continue
        a=n/fps
        if e['op'] in('look','probe'):
            r=e['req']; z=b.c(op='probe',x=r['x'],y=r['y'])['z'] if not r.get('focus_z') else r['focus_z']
            if e['op']=='look': b.c(op='aim',cx=r['x'],cy=r['y'],width=max(900,min(9000,r['width_um'])),focus=z,trans=r['light']=='transmitted'); n=b.c(op='hold',frames=still)['frames']; b.c(op='aim',trans=False)
        elif e['op']=='submit': n=b.c(op='hold',frames=fps)['frames']
        else:
            if e['op']=='move':
                P=[e['req'][s] for s in e['req']]; X=[p['x'] for p in P]; Y=[p['y'] for p in P]; b.c(op='aim',cx=sum(X)/len(X),cy=sum(Y)/len(Y),width=max(3300,min(8000,(max(X)-min(X))*1.5+3300)),focus=max(40,min(p['z'] for p in P)+40))
            b.call(e['op'],e['req']); n=b.c(op='hold',frames=3)['frames']
        tl.append(dict(i=e['i'],op=e['op'],start=round(a,3),end=round(n/fps,3)))
    hh=b.c(op='state')['hash']; b.c(op='unfilm'); b.c.close(); ff.wait(); os.remove(fifo); last=log[-1].get('hash'); json.dump(dict(fps=fps,speed=every*fps/60,duration=n/fps,fingerprint=hh,matches_recorded=(hh==last) if last else None,timeline=tl),open(out.replace('.mp4','.timeline.json'),'w')); return hh,last,n
if __name__=='__main__':
    t,lg,out=sys.argv[1:4]; p=json.load(open(t+'/tests/procedure.json')); L=[json.loads(x) for x in open(lg)]; print(film(t+'/tests/specimen.json',p['setup'],L,out))
