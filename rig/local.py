"""The same client, without a network: used to develop oracles and by tests."""
from .client import Rig,Look,RigError
from .bench import Bench,BenchError
class LocalRig(Rig):
    def __init__(s,spec,setup,log=None): s.b=Bench(spec,setup,log)
    def _call(s,op,**a):
        try: return s.b.call(op,{k:v for k,v in a.items() if v is not None})
        except BenchError as e: raise RigError(str(e)) from None
    def look(s,x,y,width_um=3000,**k): r,j=s._call("look",x=x,y=y,width_um=width_um,**k); l=Look(r); l.jpg=j; return l
