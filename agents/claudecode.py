"""Claude Code as a harbor agent, with the same hands as everybody else.

The CLI runs on this machine with no tools of its own: the only tools it is given are the rig, a shell and a way to look at a picture, and all three run inside the task container through a small RPC this class serves. So the model works in the same container, on the same hardware, as the models driven by agents.plain, and nothing it runs touches the machine the CLI sits on.

harbor run -a agents.claudecode:ClaudeCode --ak model=claude-fable-5-2 --ak effort=max
"""
import asyncio, base64, json, os, secrets, shlex, subprocess, threading, time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from harbor.agents.base import BaseAgent
from harbor.agents.capabilities import AgentCapabilities

SHELL = dict(name='shell', description='Run a command in your container (bash, working directory /app). Output is cut to 20000 characters.', inputSchema=dict(type='object', properties=dict(command=dict(type='string'), timeout_sec=dict(type='number', description='default 600, up to 3000')), required=['command']))
VIEW = dict(name='view_image', description='Look at an image file in your container (png or jpg).', inputSchema=dict(type='object', properties=dict(path=dict(type='string')), required=['path']))
JPEG = "python3 -c \"import sys,io,base64;from PIL import Image;i=Image.open(sys.argv[1]).convert('RGB');i.thumbnail((1600,1600));b=io.BytesIO();i.save(b,'JPEG',quality=88);print(base64.b64encode(b.getvalue()).decode())\" "


class ClaudeCode(BaseAgent):
    capabilities = AgentCapabilities(mcp_servers=True)
    CAPABILITIES = capabilities

    def __init__(s, logs_dir, model_name=None, model='claude-fable-5-2', effort='max', label=None, max_images=48, *a, **k):
        super().__init__(logs_dir, model_name=model_name, *a, **k)
        s.m = model; s.effort = effort; s.label = label or model; s.tok = secrets.token_hex(16); s.n = 0; s.t0 = time.time(); s.declined = None; s.cut = None

    @staticmethod
    def name(): return 'claudecode'

    def version(s): return '1.0'

    async def setup(s, environment): pass

    def log(s, **k):
        s.T.write(json.dumps(dict(t=round(time.time() - s.t0, 2), **k)) + '\n'); s.T.flush()

    async def _mcp(s, env, method, params):
        b = json.dumps(dict(jsonrpc='2.0', id=1, method=method, params=params))
        r = await env.exec(f"curl -s -m 1200 -X POST http://rig:8900/mcp -H 'Content-Type: application/json' --data-binary {shlex.quote(b)}", timeout_sec=1260)
        try: return json.loads(r.stdout)
        except Exception: return dict(error=dict(message=f'no answer from the rig ({(r.stderr or "")[:200]})'))

    async def _call(s, env, name, arg):
        """one tool call, in the container. Returns MCP content."""
        s.n += 1; d = Path(s.logs_dir); img = None
        if name in s.rig_names:
            x = await s._mcp(env, 'tools/call', dict(name=name, arguments=arg)); res = x.get('result')
            if res is None: return [dict(type='text', text=json.dumps(x.get('error')))], True
            C = res.get('content') or []
            for p in C:
                if p['type'] == 'image':
                    img = p['data']; p['mimeType'] = p.get('mimeType') or 'image/jpeg'
            txt = ' '.join(p['text'] for p in C if p['type'] == 'text')
        elif name == 'shell':
            cmd = str(arg.get('command') or '')
            if not cmd: return [dict(type='text', text='no command')], True
            e = await env.exec('cd /app && ' + cmd, timeout_sec=int(min(3000, float(arg.get('timeout_sec') or 600))))
            txt = (e.stdout or '') + (('\n[stderr] ' + e.stderr) if e.stderr else '') + f'\n[exit {e.return_code}]'
            txt = txt if len(txt) < 20000 else txt[:10000] + '\n...\n' + txt[-10000:]; C = [dict(type='text', text=txt)]
        elif name == 'view_image':
            e = await env.exec(JPEG + shlex.quote(str(arg.get('path') or '')), timeout_sec=60)
            if e.return_code: return [dict(type='text', text='could not open that file as an image')], True
            img = e.stdout.strip(); txt = 'image follows'; C = [dict(type='text', text=txt), dict(type='image', data=img, mimeType='image/jpeg')]
        else:
            return [dict(type='text', text=f'there is no tool called {name}')], True
        p = None
        if img:
            p = f'img/{s.n:04d}.jpg'; (d / p).write_bytes(base64.b64decode(img))
        s.log(kind='tool', turn=s.n, name=name, arguments=arg, result=txt[:20000], image=p)
        return C, False

    def _serve(s, env, loop):
        """a tiny RPC for the stdio MCP server the CLI starts; localhost and a token, and it only ever speaks to that one process"""
        agent = s
        class H(BaseHTTPRequestHandler):
            def log_message(self, *a): pass
            def do_POST(self):
                b = json.loads(self.rfile.read(int(self.headers['Content-Length'])) or b'{}')
                if not secrets.compare_digest(str(b.get('token')), agent.tok):
                    self.send_response(403); self.end_headers(); return
                try:
                    if b['op'] == 'tools': r = dict(tools=agent.tools)
                    else:
                        a = b['args']; C, bad = asyncio.run_coroutine_threadsafe(agent._call(env, a['name'], a['arguments']), loop).result()
                        r = dict(content=C, isError=bad)
                    body = json.dumps(r).encode(); self.send_response(200)
                except Exception as e:
                    body = json.dumps(dict(content=[dict(type='text', text=f'{type(e).__name__}: {e}')], isError=True)).encode(); self.send_response(200)
                self.send_header('Content-Type', 'application/json'); self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)
        srv = HTTPServer(('127.0.0.1', 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start(); return srv

    async def run(s, instruction, environment, context):
        d = Path(s.logs_dir); d.mkdir(parents=True, exist_ok=True); (d / 'img').mkdir(exist_ok=True); s.T = open(d / 'trajectory.jsonl', 'a')
        rigt = (await s._mcp(environment, 'tools/list', {}))['result']['tools']; s.rig_names = {t['name'] for t in rigt}
        s.tools = [dict(name=t['name'], description=t['description'], inputSchema=t['inputSchema']) for t in rigt] + [SHELL, VIEW]
        srv = s._serve(environment, asyncio.get_running_loop()); url = f'http://127.0.0.1:{srv.server_port}/'
        here = Path(__file__).resolve().parent / 'boxmcp.py'
        cfg = dict(mcpServers=dict(box=dict(type='stdio', command='python3', args=[str(here)], env=dict(BOX_RPC=url, BOX_TOKEN=s.tok))))
        (d / 'mcp.json').write_text(json.dumps(cfg)); (d / 'prompt.md').write_text(instruction)
        s.log(kind='start', model=s.label, effort=s.effort, instruction=instruction)
        cmd = ['claude', '-p', '--model', s.m, '--effort', s.effort, '--strict-mcp-config', '--mcp-config', str(d / 'mcp.json'), '--tools', '', '--allowedTools', 'mcp__box', '--setting-sources', '', '--output-format', 'stream-json', '--verbose']
        env = dict(os.environ, CLAUDE_CODE_MAX_OUTPUT_TOKENS='128000', MCP_TIMEOUT='120000', MCP_TOOL_TIMEOUT='3600000', MAX_MCP_OUTPUT_TOKENS='60000')
        p = await asyncio.create_subprocess_exec(*cmd, stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=open(d / 'stderr.txt', 'wb'), env=env, limit=64 * 2 ** 20)   # one line of the stream carries a picture
        p.stdin.write(instruction.encode()); await p.stdin.drain(); p.stdin.close()
        S = open(d / 'stream.jsonl', 'w'); served = []
        while True:
            line = await p.stdout.readline()
            if not line: break
            S.write(line.decode('utf8', 'ignore')); S.flush()
            try: e = json.loads(line)
            except ValueError: continue
            if e.get('type') == 'assistant':
                M = e['message']; mod = M.get('model')
                if mod == '<synthetic>':   # not a model: the CLI's own notice, and the one that matters is running out of subscription
                    txt = ''.join(c.get('text', '') for c in M.get('content') or [])
                    s.log(kind='cut_off', turn=s.n, reason=txt[:400]); s.cut = txt[:400]; mod = None
                if mod and mod not in served: served.append(mod); s.log(kind='served_by', model=mod)
                for c in M.get('content') or []:
                    if c['type'] == 'text' and c.get('text', '').strip(): s.log(kind='model', turn=s.n, text=c['text'], reasoning='')
                    if c['type'] == 'thinking' and (c.get('thinking') or '').strip(): s.log(kind='model', turn=s.n, text='', reasoning=c['thinking'])
            if e.get('type') == 'system' and e.get('subtype') == 'model_refusal_fallback':
                s.declined = 'the provider\'s safety system declined this task and another model would have answered'; s.log(kind='model_refusal', reason=s.declined); p.kill(); break
            if e.get('type') == 'result':
                u = e.get('usage') or {}; context.n_input_tokens = u.get('input_tokens', 0) + u.get('cache_read_input_tokens', 0); context.n_output_tokens = u.get('output_tokens', 0)
                s.log(kind='end', turns=e.get('num_turns'), usage=u, cost=e.get('total_cost_usd'), error=e.get('is_error'))
        await p.wait(); srv.shutdown()
        if s.declined: raise RuntimeError('model declined the task (safety refusal); this run has no score')
        if len(served) > 1: raise RuntimeError(f'more than one model answered: {served}')
        if s.cut: s.logger.warning('the run was cut short, not finished by the model: ' + s.cut); (Path(s.logs_dir) / 'CUT-OFF').write_text(s.cut)
