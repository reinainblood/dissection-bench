"""A plain tool loop for models behind an OpenAI-style chat endpoint: the rig's own tools, a shell, and a way to look at files.
No cap on output or reasoning tokens, highest reasoning effort the server offers, reasoning sent back with every turn and written to disk.
harbor run -a agents.plain:Plain --ak endpoint=... --ak model=... (keys from PLAIN_KEY / PLAIN_KEY_HEADER environment)"""
import asyncio, base64, json, os, re, shlex, time, urllib.request, urllib.error
from pathlib import Path
from harbor.agents.base import BaseAgent
from harbor.agents.capabilities import AgentCapabilities
SHELL=dict(type='function',function=dict(name='shell',description='Run a command in your container (bash, working directory /app). Output is cut to 20000 characters.',parameters=dict(type='object',properties=dict(command=dict(type='string'),timeout_sec=dict(type='number',description='default 600, up to 3000')),required=['command'])))
VIEW=dict(type='function',function=dict(name='view_image',description='Look at an image file in your container (png or jpg).',parameters=dict(type='object',properties=dict(path=dict(type='string')),required=['path'])))
def redact(s): return re.sub(r'w[ks]-[\w]+','<redacted>',s)
class Plain(BaseAgent):
    capabilities=AgentCapabilities(mcp_servers=True)
    CAPABILITIES=capabilities
    def __init__(s,logs_dir,model_name=None,endpoint=None,model=None,effort='max',max_images=48,temperature=None,label=None,*a,**k):
        super().__init__(logs_dir,model_name=model_name,*a,**k); s.ep=endpoint.rstrip('/'); s.m=model; s.effort=effort; s.max_images=int(max_images); s.temp=temperature; s.label=label or model
    @staticmethod
    def name(): return 'plain'
    def version(s): return '1.0'
    async def setup(s,environment): pass
    def _post(s,body):
        H={'Content-Type':'application/json','User-Agent':'bench/1.0'}; k,q=os.environ.get('PM_KEY',''),os.environ.get('PM_SECRET','')
        if k.startswith('wk-'): H.update({'Modal-Key':k,'Modal-Secret':q})
        elif q: H['Authorization']=f'Bearer {k}.{q}'
        else: H['Authorization']='Bearer '+k
        r=urllib.request.Request(s.ep+'/chat/completions',data=json.dumps(body).encode(),headers=H); return json.loads(urllib.request.urlopen(r,timeout=3000).read())
    async def _chat(s,msgs,tools):
        body=dict(model=s.m,messages=msgs,tools=tools,tool_choice='auto',reasoning_effort=s.effort)
        if s.temp is not None: body['temperature']=float(s.temp)
        for i in range(12):
            try: return await asyncio.to_thread(s._post,body)
            except urllib.error.HTTPError as e:
                t=redact(e.read().decode('utf8','ignore')[:600]); s.logger.warning(f'HTTP {e.code} {t}')
                if e.code in(400,401,403,404,413,422): raise RuntimeError(f'endpoint returned an error: {e.code} {t}')
            except Exception as e: s.logger.warning(f'{type(e).__name__}: {redact(str(e))[:200]}')
            await asyncio.sleep(min(90,5*1.7**i))
        raise RuntimeError('endpoint unreachable after 12 tries')
    async def _mcp(s,env,method,params):
        b=json.dumps(dict(jsonrpc='2.0',id=1,method=method,params=params)); r=await env.exec(f"curl -s -m 1200 -X POST http://rig:8900/mcp -H 'Content-Type: application/json' --data-binary {shlex.quote(b)}",timeout_sec=1260)
        try: return json.loads(r.stdout)
        except Exception: return dict(error=dict(message=f'no answer from the rig ({(r.stderr or "")[:200]})'))
    async def run(s,instruction,environment,context):
        d=Path(s.logs_dir); d.mkdir(parents=True,exist_ok=True); (d/'img').mkdir(exist_ok=True); T=open(d/'trajectory.jsonl','a'); n=0; t0=time.time(); use=dict(prompt=0,completion=0); rigt=(await s._mcp(environment,'tools/list',{}))['result']['tools']; names={t['name'] for t in rigt}
        tools=[dict(type='function',function=dict(name=t['name'],description=t['description'],parameters=t['inputSchema'])) for t in rigt]+[SHELL,VIEW]; film='new_specimen' in names
        def log(**k): T.write(json.dumps(dict(t=round(time.time()-t0,2),**k))+'\n'); T.flush()
        msgs=[dict(role='user',content=instruction)]; log(kind='start',model=s.label,effort=s.effort,instruction=instruction); nudge=0; done=False
        served=[]
        while not done:
            # keep the newest pictures; the oldest leave a quarter at a time, their text stays
            at=[(i,j) for i,m in enumerate(msgs) if isinstance(m.get('content'),list) for j,c in enumerate(m['content']) if c.get('type')=='image_url']
            if len(at)>s.max_images:
                for i,j in at[:len(at)-s.max_images+s.max_images//4]: msgs[i]['content'][j]=dict(type='text',text='[older picture no longer shown]')
            r=await s._chat(msgs,tools); u=r.get('usage') or {}; use['prompt']+=u.get('prompt_tokens',0); use['completion']+=u.get('completion_tokens',0); c=r['choices'][0]; m=c['message']; why=m.get('reasoning_content') or m.get('reasoning') or ''; calls=m.get('tool_calls') or []; n+=1
            log(kind='model',turn=n,reasoning=why,text=m.get('content') or '',calls=[dict(name=q['function']['name'],arguments=q['function']['arguments']) for q in calls],finish=c.get('finish_reason'),usage=u)
            if c.get('finish_reason') in('content_filter','refusal') or m.get('refusal'):   # the model or its provider declined. That is not a rig error and not a zero
                log(kind='model_refusal',turn=n,reason=str(m.get('refusal') or c.get('finish_reason'))[:500]); raise RuntimeError('model declined the task (safety refusal); this run has no score')
            if r.get('model') and r['model'] not in served: served.append(r['model']); log(kind='served_by',turn=n,model=r['model'])   # who really answered
            a=dict(role='assistant',content=m.get('content') or ''); 
            if why: a['reasoning_content']=why
            if calls: a['tool_calls']=calls
            msgs.append(a); context.n_input_tokens=use['prompt']; context.n_output_tokens=use['completion']
            if not calls:
                nudge+=1
                if nudge>3 or (film and nudge>1): break
                msgs.append(dict(role='user',content='If you are finished, '+('make sure /app/oracle.py is in place and reply with DONE.' if film else 'call submit. Nothing is handed in until you do.')+' Otherwise carry on.')); log(kind='nudge'); continue
            pics=[]
            for q in calls:
                f=q['function']['name']; 
                try: arg=json.loads(q['function']['arguments'] or '{}')
                except ValueError: msgs.append(dict(role='tool',tool_call_id=q['id'],content='arguments were not valid JSON')); log(kind='tool',turn=n,name=f,error='bad json'); continue
                img=None
                if f in names:
                    x=await s._mcp(environment,'tools/call',dict(name=f,arguments=arg)); res=x.get('result'); txt=' '.join(p['text'] for p in res['content'] if p['type']=='text') if res else json.dumps(x.get('error')); img=next((p['data'] for p in (res or {}).get('content',[]) if p['type']=='image'),None)
                    if f=='submit' and not film and res and (not res.get('isError') or 'already submitted' in txt): done=True   # it may have been handed in through the Python client
                elif f=='shell':
                    e=await environment.exec('cd /app && '+str(arg.get('command','')),timeout_sec=int(min(3000,float(arg.get('timeout_sec') or 600)))) if arg.get('command') else None; txt='no command' if e is None else ((e.stdout or '')+(('\n[stderr] '+e.stderr) if e.stderr else '')+f'\n[exit {e.return_code}]'); txt=txt if len(txt)<20000 else txt[:10000]+'\n...\n'+txt[-10000:]
                elif f=='view_image':
                    e=await environment.exec(f"python3 -c \"import sys,io,base64;from PIL import Image;i=Image.open(sys.argv[1]).convert('RGB');i.thumbnail((1600,1600));b=io.BytesIO();i.save(b,'JPEG',quality=88);print(base64.b64encode(b.getvalue()).decode())\" {shlex.quote(str(arg.get('path','')))}",timeout_sec=60); ok=e.return_code==0; img=e.stdout.strip() if ok else None; txt='image follows' if ok else 'could not open it: '+(e.stderr or '')[-300:]
                else: txt=f'there is no tool called {f}'
                p=None
                if img: p=f'img/{n:04d}-{len(pics)}.jpg'; (d/p).write_bytes(base64.b64decode(img)); pics.append((f,txt,img))
                msgs.append(dict(role='tool',tool_call_id=q['id'],content=txt)); log(kind='tool',turn=n,name=f,arguments=arg,result=txt[:20000],image=p)
            if pics: msgs.append(dict(role='user',content=[x for f,t,i in pics for x in (dict(type='text',text='Picture from '+f+(': '+json.loads(t)['image'] if f=='look' and t.startswith('{') else '')),dict(type='image_url',image_url=dict(url='data:image/jpeg;base64,'+i)))]))
        log(kind='end',submitted=done,turns=n,usage=use)
