"""The rig's network face. One HTTP server, two doors onto the same operations:
  POST /op/<name>   JSON in, JSON out        (the Python client, curl)
  POST /mcp         Model Context Protocol   (any harness that speaks MCP; pictures come back as images)
Nothing here can read the specimen's truth file back to the caller: only what Bench returns leaves this process."""
import base64, json, os, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from .bench import Bench, BenchError
ARM={'type':'string','enum':['left','right']}
GOAL=lambda side:{'type':'object','description':f'Target for the {side} arm. Omitted fields stay as they are.','properties':{'x':{'type':'number','description':'um'},'y':{'type':'number','description':'um'},'z':{'type':'number','description':'um above the dish'},'yaw':{'type':'number','description':'degrees, direction from the tip back toward the handle. '+('105..255' if side=='left' else '-75..75')},'speed':{'type':'number','description':'um/s, 10..3000, default 400'}},'additionalProperties':False}
TOOLS=[
 ('look','Take a microscope picture. Returns the image and its id (cite ids as evidence). Axis numbers along the edges are micrometres.',{'x':{'type':'number'},'y':{'type':'number'},'width_um':{'type':'number','description':'field width, 200..14000, default 3000'},'focus_z':{'type':'number','description':'height in focus; omitted = autofocus on the centre'},'light':{'type':'string','enum':['ring','transmitted']},'stereo':{'type':'boolean','description':'return left and right eye views side by side'},'tools':{'type':'boolean','description':'false = take the picture with the instruments swung out of view'}},['x','y']),
 ('probe','Autofocus on one point and report the height of the surface there (um, about +-6).',{'x':{'type':'number'},'y':{'type':'number'}},['x','y']),
 ('move','Move one or both arms in a straight line to a target, at the same time. Anything gripped comes along; anything in the way is pushed.',{'left':GOAL('left'),'right':GOAL('right')},[]),
 ('grip','Close the forceps until the pads press with this force. Too little slips, too much crushes.',{'arm':ARM,'force_mN':{'type':'number','description':'0.05..30'}},['arm','force_mN']),
 ('release','Open the forceps to a gap.',{'arm':ARM,'gap_um':{'type':'number','description':'20..600, default 220'}},['arm']),
 ('mount','Change the instrument on an arm (drops whatever it holds, swings out to rest).',{'arm':ARM,'instrument':{'type':'string','enum':['forceps','needle','scissors']}},['arm','instrument']),
 ('cut','Close the scissors once. The lower blade is at the tip height; tissue between the blades along length_um back from the tip is severed.',{'arm':ARM,'length_um':{'type':'number','description':'20..600, default 200'}},['arm']),
 ('pin','Push a minuten pin straight down at the arm\'s tip position into the dish. 12 pins in the box.',{'arm':ARM},['arm']),
 ('unpin','Pull a pin out.',{'pin':{'type':'integer'}},['pin']),
 ('park','Swing an arm out of the way (drops whatever it holds).',{'arm':ARM},['arm']),
 ('wait','Let things settle.',{'seconds':{'type':'number','description':'0.1..60'}},[]),
 ('status','Arms, bench clock, dish zones.',{},[]),
 ('submit','End the session and hand in the specimen as it lies, with your findings. Can be called once.',{'findings':{'type':'object','description':'question id -> {"answer": ..., "evidence": ["img-0001", ...]}'},'specimen_condition':{'type':'string','enum':['intact','damaged','lost']},'notes':{'type':'string'}},['findings','specimen_condition'])]
class State:
    def __init__(s): s.lock=threading.Lock(); s.b=None; s.k=0; s.practice=[]
S=State()
def start(i=0):
    spec=S.practice[i]; S.k+=1
    if S.b: S.b.c.close()
    S.b=Bench(spec,S.setup,os.path.join(S.logdir,'bench.jsonl' if not S.many else f'practice-{S.k:03d}.jsonl'))
def call(op,req):
    with S.lock:
        if op=='new_specimen':
            if not S.many: raise BenchError('there is only one specimen')
            i=req.get('number',1)
            if not isinstance(i,int) or not 1<=i<=len(S.practice): raise BenchError(f'number must be 1..{len(S.practice)}')
            start(i-1); return dict(S.b.call('status',{}),specimen=i)
        r=S.b.call(op,req); return r if not isinstance(r,tuple) else dict(r[0],jpeg_base64=base64.b64encode(r[1]).decode())
def tools():
    t=[dict(name=n,description=d,inputSchema=dict(type='object',properties=p,required=q,additionalProperties=False)) for n,d,p,q in TOOLS]
    if S.many: t.append(dict(name='new_specimen',description='Put a fresh practice specimen under the microscope (the current one is discarded).',inputSchema=dict(type='object',properties={'number':{'type':'integer','minimum':1,'maximum':len(S.practice)}},required=['number'],additionalProperties=False)))
    return t
def mcp(m):
    i,me,p=m.get('id'),m.get('method',''),m.get('params') or {}
    if i is None: return None
    ok=lambda r:dict(jsonrpc='2.0',id=i,result=r)
    if me=='initialize': return ok(dict(protocolVersion=p.get('protocolVersion','2025-06-18'),capabilities=dict(tools={}),serverInfo=dict(name='rig',version='1.0')))
    if me=='ping': return ok({})
    if me=='tools/list': return ok(dict(tools=tools()))
    if me in('resources/list','prompts/list','resources/templates/list'): return ok({me.split('/')[0] if me!='resources/templates/list' else 'resourceTemplates':[]})
    if me=='tools/call':
        try: r=call(p.get('name',''),p.get('arguments') or {})
        except BenchError as e: return ok(dict(content=[dict(type='text',text='not done: '+str(e))],isError=True))
        except TypeError as e: return ok(dict(content=[dict(type='text',text='not done: bad arguments ('+str(e).split('do_')[-1]+')')],isError=True))
        j=r.pop('jpeg_base64',None); c=[dict(type='text',text=json.dumps(r))]
        if j: c.append(dict(type='image',data=j,mimeType='image/jpeg'))
        return ok(dict(content=c))
    return dict(jsonrpc='2.0',id=i,error=dict(code=-32601,message='method not found'))
class H(BaseHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    def log_message(s,*a): pass
    def send(s,c,b,ct='application/json'): b=b if isinstance(b,bytes) else json.dumps(b).encode(); s.send_response(c); s.send_header('Content-Type',ct); s.send_header('Content-Length',str(len(b))); s.end_headers(); s.wfile.write(b)
    def do_GET(s): s.send(200,dict(ok=True)) if s.path=='/healthz' else s.send(405,dict(error='use POST'))
    def do_DELETE(s): s.send(200,{})
    def do_POST(s):
        try: b=json.loads(s.rfile.read(int(s.headers.get('Content-Length') or 0)) or b'{}')
        except ValueError: return s.send(400,dict(error='body is not JSON'))
        if s.path.rstrip('/')=='/mcp':
            r=[q for q in (mcp(m) for m in (b if isinstance(b,list) else [b])) if q is not None]
            return s.send(202,b'') if not r else s.send(200,r if isinstance(b,list) else r[0])
        if s.path.startswith('/op/'):
            try: return s.send(200,call(s.path[4:],b))
            except BenchError as e: return s.send(400,dict(error=str(e)))
            except TypeError as e: return s.send(400,dict(error='bad arguments: '+str(e).split('do_')[-1]))
        s.send(404,dict(error='not found'))
def main():
    d=sys.argv[1]; cfg=json.load(open(os.path.join(d,'rig.json'))); S.setup=cfg['setup']; S.many=cfg.get('practice',False); S.practice=[os.path.join(d,q) for q in cfg['specimens']]; S.logdir=os.environ.get('RIG_LOG','/rig/log'); os.makedirs(S.logdir,exist_ok=True); start(0)
    print('rig ready',flush=True); ThreadingHTTPServer(('0.0.0.0',int(os.environ.get('RIG_PORT','8900'))),H).serve_forever()
if __name__=='__main__': main()
