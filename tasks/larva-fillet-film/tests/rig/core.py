"""Thin client for the engine process."""
import json,subprocess,os,numpy as np,tempfile
BIN=os.environ.get('RIGCORE',os.path.join(os.path.dirname(__file__),'..','core','target','release','rigcore'))
class Core:
    def __init__(s,spec=None):
        s.p=subprocess.Popen([BIN],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1); s.tmp=tempfile.mkdtemp(prefix='rig'); s.n=s.nb=0
        if spec: r=s(op='load',path=spec); s.n,s.nb=r['n'],r['bonds']; s.spec=spec
    def __call__(s,**c):
        s.p.stdin.write(json.dumps(c)+'\n'); s.p.stdin.flush(); l=s.p.stdout.readline()
        if not l: raise RuntimeError('engine died on '+c.get('op','?'))
        r=json.loads(l)
        if 'error' in r: raise RuntimeError(r['error'])
        return r
    def look(s,w=960,h=720,**k):
        f=s.tmp+'/f.rgb'; r=s(op='look',out=f,w=w,h=h,**k); return np.fromfile(f,np.uint8).reshape(h,w,3),r
    def dump(s):
        f=s.tmp+'/d.bin'; s(op='dump',out=f); b=open(f,'rb').read(); n=s.n; x=np.frombuffer(b,'<f4',3*n).reshape(n,3); d=np.frombuffer(b,'<f4',n,12*n); pin=np.frombuffer(b,np.uint8,n,16*n); a=np.frombuffer(b,np.uint8,s.nb,17*n); return x,d,pin,a
    def close(s):
        try: s.p.stdin.close(); s.p.wait(5)
        except Exception: s.p.kill()
