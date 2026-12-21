"""The same plain loop for models served through a Responses endpoint (the only one where OpenAI's reasoning models take tools).
Same tools, same prompt, same nudge, no cap on output. Reasoning goes back to the model as the encrypted items it came in, so nothing it thought is lost between turns.
Pictures stay until the prompt nears the long-context price step; then the older half is replaced by a line of text.
Every call is written to a ledger with its price, and no call starts once the ledger reaches the budget.
harbor run -a agents.responses:Responses --ak endpoint=... --ak model=... --ak ledger=... --ak budget=... (key from RESPONSES_KEY)"""
import asyncio, fcntl, json, os, time, urllib.request, urllib.error
from agents.plain import Plain
PRICE=dict(new=8.0,cached=.40,write=10.0,out=40.0); STEP=272000; LONG=dict(new=16.0,cached=.80,write=20.0,out=60.0)   # dollars per million tokens, 17 December 2026
def cost(u):
    d=u.get('input_tokens_details') or {}; n=u.get('input_tokens',0); c=d.get('cached_tokens',0) or 0; w=d.get('cache_write_tokens',d.get('cache_creation_tokens',0)) or 0; P=LONG if n>STEP else PRICE
    return ((n-c-w)*P['new']+c*P['cached']+w*P['write']+u.get('output_tokens',0)*P['out'])/1e6
class Responses(Plain):
    def __init__(s,*a,ledger=None,budget=0,keep_tokens=235000,**k):
        k['max_images']=10**9; super().__init__(*a,**k); s.ledger=ledger; s.budget=float(budget); s.keep=int(keep_tokens); s.raw=[]; s.last=0; s.run_id=f'{s.m}-{time.time_ns()}'; s.summary=True
    @staticmethod
    def name(): return 'responses'
    def _spent(s):
        try: return sum(json.loads(l)['usd'] for l in open(s.ledger))
        except FileNotFoundError: return 0.0
    def _post(s,body):
        r=urllib.request.Request(s.ep+'/responses',data=json.dumps(body).encode(),headers={'Content-Type':'application/json','User-Agent':'bench/1.0','Accept':'text/event-stream','Authorization':'Bearer '+os.environ['RESPONSES_KEY']})
        with urllib.request.urlopen(r,timeout=1800) as f:
            for l in f:
                if not l.startswith(b'data:'): continue
                e=json.loads(l[5:].strip() or b'{}') if l[5:].strip()!=b'[DONE]' else {}
                if e.get('type') in('response.completed','response.incomplete'): return e['response']
                if e.get('type')=='response.failed': raise RuntimeError('failed: '+json.dumps(e['response'].get('error'))[:400])
                if e.get('type')=='error': raise RuntimeError('error: '+json.dumps(e)[:400])
        raise RuntimeError('stream ended early')
    def _input(s,msgs):
        I=[]; k=0
        for m in msgs:
            c=m.get('content')
            if m['role']=='assistant': I+=s.raw[k]; k+=1
            elif m['role']=='tool': I.append(dict(type='function_call_output',call_id=m['tool_call_id'],output=c))
            else: I.append(dict(role='user',content=c if isinstance(c,str) else [dict(type='input_text',text=x['text']) if x['type']=='text' else dict(type='input_image',image_url=x['image_url']['url'],detail='high') for x in c]))
        return I
    async def _chat(s,msgs,tools):
        if s.ledger and s.budget and s._spent()>=s.budget: raise RuntimeError('budget reached; no further calls')
        if s.last>s.keep:
            at=[(m,j) for m in msgs if isinstance(m.get('content'),list) for j,c in enumerate(m['content']) if c.get('type')=='image_url']
            for m,j in at[:len(at)//2]: m['content'][j]=dict(type='text',text='[older picture no longer shown]')
        T=[dict(type='function',strict=False,**{k:t['function'][k] for k in('name','description','parameters')}) for t in tools]
        for i in range(12):
            body=dict(model=s.m,input=s._input(msgs),tools=T,store=False,stream=True,prompt_cache_key=s.run_id[-60:],reasoning=dict(effort=s.effort,**(dict(summary='auto') if s.summary else {})))
            try: r=await asyncio.to_thread(s._post,body); break
            except urllib.error.HTTPError as e:
                t=e.read().decode('utf8','ignore')[:800].replace(os.environ['RESPONSES_KEY'],'<key>'); s.logger.warning(f'HTTP {e.code} {t}')
                if 'summar' in t and 'verif' in t: s.summary=False; continue
                if e.code==400 and any(w in t.lower() for w in('usage polic','flagged','safety')): return dict(model=s.m,choices=[dict(finish_reason='refusal',message=dict(refusal=t))],usage={})
                if e.code in(400,401,403,404,413,422) or 'insufficient_quota' in t: raise RuntimeError(f'endpoint returned an error: {e.code} {t}')
            except Exception as e:
                t=str(e)[:400]; s.logger.warning(f'{type(e).__name__}: {t}')
                if any(w in t.lower() for w in('usage polic','flagged','safety')): return dict(model=s.m,choices=[dict(finish_reason='refusal',message=dict(refusal=t))],usage={})
            await asyncio.sleep(min(90,5*1.7**i))
        else: raise RuntimeError('endpoint unreachable after 12 tries')
        u=r.get('usage') or {}; s.last=u.get('input_tokens',0); o=r['output']; s.raw.append([{k:v for k,v in x.items() if k!='status'} for x in o])
        if s.ledger:
            with open(s.ledger,'a') as f: fcntl.flock(f,fcntl.LOCK_EX); f.write(json.dumps(dict(t=round(time.time()),run=str(s.logs_dir).split('/jobs/')[-1].split('/')[0],usd=round(cost(u),5),usage=u))+'\n')
        P=[p for x in o if x['type']=='message' for p in x['content']]; ref=next((p['refusal'] for p in P if p['type']=='refusal'),None); why=(r.get('incomplete_details') or {}).get('reason')
        return dict(model=r.get('model'),usage=dict(prompt_tokens=u.get('input_tokens',0),completion_tokens=u.get('output_tokens',0),**{k:v for k,v in u.items() if k.endswith('details')}),choices=[dict(finish_reason='refusal' if ref else why or 'stop',message=dict(refusal=ref,content=''.join(p.get('text','') for p in P if p['type']=='output_text'),reasoning_content='\n\n'.join(q['text'] for x in o if x['type']=='reasoning' for q in x.get('summary') or []),tool_calls=[dict(id=x['call_id'],type='function',function=dict(name=x['name'],arguments=x['arguments'])) for x in o if x['type']=='function_call']))])
