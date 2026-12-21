"""A stdio MCP server that hands Claude Code the tools the other models get: the rig, a shell in the task container, and a way to look at a picture.
It holds nothing itself; every call goes to the harbor agent's little RPC, which runs it in the container. Started by agents.claudecode (see claudecode.py) with the RPC address and token in the environment."""
import base64, json, os, sys, urllib.request

URL, TOK = os.environ['BOX_RPC'], os.environ['BOX_TOKEN']


def rpc(op, args=None, timeout=3600):
    b = json.dumps(dict(op=op, args=args or {}, token=TOK)).encode()
    r = urllib.request.Request(URL, data=b, headers={'Content-Type': 'application/json'})
    return json.loads(urllib.request.urlopen(r, timeout=timeout).read())


def out(m):
    sys.stdout.write(json.dumps(m) + '\n')
    sys.stdout.flush()


def main():
    tools = rpc('tools')['tools']
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            m = json.loads(line)
        except ValueError:
            continue
        i, meth = m.get('id'), m.get('method')
        if i is None:                                   # a notification wants no answer
            continue
        try:
            if meth == 'initialize':
                out(dict(jsonrpc='2.0', id=i, result=dict(protocolVersion=(m.get('params') or {}).get('protocolVersion', '2025-06-18'), capabilities=dict(tools=dict()), serverInfo=dict(name='box', version='1.0'))))
            elif meth == 'ping':
                out(dict(jsonrpc='2.0', id=i, result={}))
            elif meth == 'tools/list':
                out(dict(jsonrpc='2.0', id=i, result=dict(tools=tools)))
            elif meth == 'tools/call':
                p = m.get('params') or {}
                r = rpc('call', dict(name=p.get('name'), arguments=p.get('arguments') or {}))
                out(dict(jsonrpc='2.0', id=i, result=dict(content=r['content'], isError=bool(r.get('isError')))))
            else:
                out(dict(jsonrpc='2.0', id=i, error=dict(code=-32601, message=f'no method {meth}')))
        except Exception as e:
            out(dict(jsonrpc='2.0', id=i, result=dict(content=[dict(type='text', text=f'{type(e).__name__}: {e}')], isError=True)))


main()
