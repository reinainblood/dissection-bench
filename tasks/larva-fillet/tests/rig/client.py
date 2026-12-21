"""Python client for the dissection rig. Standard library only (Look.array needs numpy and Pillow).

    from rig import Rig
    rig = Rig()                                   # talks to $RIG_URL
    shot = rig.look(0, 0, width_um=8000)          # shot.save('a.jpg'), shot.id, shot.um_per_px, shot.to_um(px, py)
    rig.move(left=dict(x=-1500, y=0, z=180, yaw=180, speed=150))
    rig.grip('left', force_mN=2); rig.release('left')
Every call returns the arms' state and the bench clock. Errors raise RigError; a call that raises leaves the specimen unchanged.
"""
import base64, io, json, os, urllib.request, urllib.error
class RigError(Exception): pass
class Look(dict):
    """One picture. x grows to the right and y grows up, in micrometres; pixel (0,0) is the top left corner."""
    jpg=b''
    @property
    def id(s): return s['image']
    @property
    def um_per_px(s): return s['um_per_px']
    def save(s,path): open(path,'wb').write(s.jpg); return path
    def array(s):
        import numpy as np; from PIL import Image
        return np.asarray(Image.open(io.BytesIO(s.jpg)).convert('RGB'))
    def to_um(s,px,py): return s['center'][0]+(px-480)*s.um_per_px, s['center'][1]-(py-360)*s.um_per_px
    def to_px(s,x,y): return 480+(x-s['center'][0])/s.um_per_px, 360-(y-s['center'][1])/s.um_per_px
class Rig:
    def __init__(s,url=None,timeout=600): s.url=(url or os.environ.get('RIG_URL','http://localhost:8900')).rstrip('/'); s.t=timeout
    def _call(s,op,**a):
        q=urllib.request.Request(s.url+'/op/'+op,data=json.dumps({k:v for k,v in a.items() if v is not None}).encode(),headers={'Content-Type':'application/json'})
        try: r=json.loads(urllib.request.urlopen(q,timeout=s.t).read())
        except urllib.error.HTTPError as e: raise RigError(json.loads(e.read() or b'{}').get('error',str(e))) from None
        return r
    def status(s): return s._call('status')
    def look(s,x,y,width_um=3000,focus_z=None,light='ring',stereo=False,tools=True):
        r=s._call('look',x=x,y=y,width_um=width_um,focus_z=focus_z,light=light,stereo=stereo,tools=tools); l=Look({k:v for k,v in r.items() if k!='jpeg_base64'}); l.jpg=base64.b64decode(r['jpeg_base64']); return l
    def probe(s,x,y): return s._call('probe',x=x,y=y)
    def move(s,left=None,right=None): return s._call('move',left=left,right=right)
    def grip(s,arm,force_mN=1.0): return s._call('grip',arm=arm,force_mN=force_mN)
    def release(s,arm,gap_um=220): return s._call('release',arm=arm,gap_um=gap_um)
    def mount(s,arm,instrument): return s._call('mount',arm=arm,instrument=instrument)
    def park(s,arm): return s._call('park',arm=arm)
    def cut(s,arm,length_um=200): return s._call('cut',arm=arm,length_um=length_um)
    def pin(s,arm): return s._call('pin',arm=arm)
    def unpin(s,pin): return s._call('unpin',pin=pin)
    def wait(s,seconds=1.0): return s._call('wait',seconds=seconds)
    def new_specimen(s,number=1): return s._call('new_specimen',number=number)
    def submit(s,findings=None,specimen_condition='intact',notes=''): return s._call('submit',findings=findings or {},specimen_condition=specimen_condition,notes=notes)
