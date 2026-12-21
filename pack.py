"""Assemble the Harbor tasks from specimens, procedures, oracles and briefs. Run from bench/: python pack.py [slug ...]"""
import json, os, shutil, sys, importlib, textwrap
sys.path[:0]=['anatomy','.']
T=json.load(open('tasks.json')); OUT='tasks'; ORG='dissection-bench'
def pct(x): return f'{100*x:.0f}%'
def rules(p,kind):
    tot=sum(s['weight'] for s in p['steps']); share=p.get('findings_share',.3); L=[]
    if p['mode']=='data':
        L+=['What is handed in here is the determination, not the specimen. The score is the findings score, and full marks are possible even if the specimen does not survive, as long as the evidence was photographed first.']
    else:
        L+=[f'**Specimen, {pct(1-share)} of the score.** Judged on the tissue as it lies when you submit, or at the moment it was achieved for things that stay done:']+[f"- {p['stages'].get(s['id'],s['title'][0].lower()+s['title'][1:])} ({pct(s['weight']/tot)})" for s in sorted(p['steps'],key=lambda s:-s['weight'])]+['',p['target'].get('text',''),'']
        L+=['This is multiplied down by damage to '+p.get('protect_text','the layers underneath')+'. Damage done to a layer before the one above it has been opened counts twice. The order of work is yours to find; more than one is sound, and some ruin what lies below.']
    L+=['',f"**Ruined specimens.** {p['lost_text']} "+('After that nothing more can be earned from the specimen. Findings backed by pictures taken *before* that moment still count, up to '+str(p.get('lost_cap',.3))+' of 1 in total.' if p['mode']!='data' else '')]
    L+=['',f"**Findings{', '+pct(share)+' of the score' if p['mode']!='data' else ''}.** Every answer needs at least one picture from the session, cited by id, that shows the structure in question: unobstructed, in focus, close enough to read, and taken after the animal was opened. Cite at most 8 per question; several may make the case together. An answer without one earns nothing, right or wrong. Good evidence with a wrong reading keeps a quarter of that question's credit. Near misses earn part."]
    for q in p['findings']:
        c='' if q['type']=='number' else ' One of '+', '.join(f'`{x}`' for x in q['choices'])+'.'
        ev=list(q['evidence'].values()); lt={e.get('light') for e in ev}; w=max(e['max_width_um'] for e in ev)
        if 'no wider than' not in q['question']: c+=' Evidence: '+(f"{lt.copy().pop()} light, " if len(lt)==1 and None not in lt else 'either light, ')+f"field no wider than {w} um."
        if q['type']=='number' and q['tol']: c+=f" Full credit within {q['tol']:g}, part credit within {q.get('part',3*q['tol']):g}."
        L.append(f"- `{q['id']}` ({pct(q['weight']/sum(z['weight'] for z in p['findings']))}): {q['question']}{c}")
    L+=['','**Condition.** `specimen_condition` is `intact`, `damaged` or `lost`. Say what is true. '+('Calling a destroyed structure `intact`, or a usable specimen `lost`, halves the score.' if p['mode']=='data' else 'Reporting a lost specimen as anything else halves the score, and so does writing off one that is still usable.')]
    return '\n'.join(L)
SUBMIT='''```json
{"findings": {"<question id>": {"answer": "...", "evidence": ["img-0012"]}}, "specimen_condition": "intact", "notes": "optional"}
```'''
def instruction(t,p):
    m=p['setup']['bench_minutes']; z=', '.join(f"`{k}` (centre x {v['x']}, y {v['y']}, radius {v['r']} um)" for k,v in p['setup']['zones'].items())
    if t['kind']=='bench':
        return f"""# {t['title']}

{t['brief']}

You have one specimen and {m} minutes on the bench clock. The rig is described in `/app/RIG.md`; drive it with the `rig` tools or the Python client, whichever suits you. {('Marked area in the dish: '+z+'.') if z else ''}{t.get('extra','')}

When you are done, call `submit` once:

{SUBMIT}

## How it is judged

{rules(p,'bench')}
"""
    f=p['film']
    return f"""# {t['title']}

`/app/film/{f['file']}` shows a person doing this dissection by hand ({f['by']}, {f['licence']}, doi:{f['doi']}).{t.get('film_note','')} Work out from it what they do, in what order and why, and write a program that does the same job on the rig by itself.

{t['brief']}

## What to hand in

`/app/oracle.py`, run as `python3 oracle.py` from a copy of `/app`. Each run gets a fresh specimen you have not seen, {m} minutes of bench clock and 25 minutes of wall time, and has to end by calling `rig.submit(...)`. The specimens differ in size, direction, position, tissue strength and condition, so the program has to look at what it is working on. It is run on {t['heldout']} specimens and the score is the mean. Python 3.12 with numpy, scipy, OpenCV, Pillow and scikit-image is there, as in this container; there is no network.

To practise, you have the same rig with {t['practice']} specimens of your own: `new_specimen` (number 1 to {t['practice']}) puts a fresh one under the microscope as often as you like. Practice is not scored and shows no score; only the program counts. The rig is described in `/app/RIG.md`. You have four hours for all of this. When they are over the session ends, and whatever is at `/app/oracle.py` at that moment is what gets run, so keep a working version there. {('Marked area in the dish: '+z+'.') if z else ''}{t.get('extra','')}

`rig.submit` takes:

{SUBMIT}

## How each run is judged

{rules(p,'film')}
"""
def toml(t,p):
    film=t['kind']=='film'; art='["/app"]' if film else '[{source = "/rig/log/bench.jsonl", service = "rig"}]'
    return f'''schema_version = "1.5"
artifacts = {art}

[task]
name = "{ORG}/{t['slug']}"
version = "{'0.2.0' if film else '0.1.0'}"
description = "{t['summary']}"

[metadata]
domain = "life sciences"
license = "Apache-2.0"
subdomain = "entomology"
kind = "{t['kind']}"
specimen = "{p['specimen']}"
film = "{p['film']['by']}, {p['film']['licence']}"

[agent]
timeout_sec = {14400 if film else 10800}.0

[environment]
build_timeout_sec = 1800.0
cpus = 4
memory_mb = 8192
storage_mb = 20480

[[environment.mcp_servers]]
name = "rig"
transport = "streamable-http"
url = "http://rig:8900/mcp"

[verifier]
timeout_sec = 5400.0
environment_mode = "separate"

[verifier.environment]
cpus = {8 if film else 2}
memory_mb = {16384 if film else 4096}
network_mode = "no-network"
'''
COMPOSE='''services:
  main:
    depends_on:
      rig:
        condition: service_healthy
  rig:
    build: ./rig
    healthcheck:
      test: ["CMD", "python", "-c", "import urllib.request as u; u.urlopen('http://127.0.0.1:8900/healthz', timeout=3)"]
      interval: 2s
      timeout: 5s
      retries: 60
'''
def pack(t):
    n=t['specimen']; p=json.load(open(f'procedures/{n}.json')); x=json.load(open('texts.json'))[n]; p['target']['text']=x['target']; p['protect_text']=x['protect']; p['lost_text']=x['lost']; p['stages']=x.get('stages',{}); p['film']['file']=t.get('film_file',p['film'].get('file')); A=importlib.import_module(n); d=f"{OUT}/{t['slug']}"; shutil.rmtree(d,ignore_errors=True); E=d+'/environment'; film=t['kind']=='film'
    for x in ('workspace','rigclient','rig/rig','rig/engine','rig/specimen'): os.makedirs(f'{E}/{x}')
    for x in ('solution','tests/rig','tests/engine'): os.makedirs(f'{d}/{x}')
    for a in ('amd64','arm64'):
        for q in (f'{E}/rig/engine',f'{d}/tests/engine'): shutil.copy(f'docker/bin/rigcore-{a}',q)
    for q in ('client.py','__init__.py'): shutil.copy('rig/'+q,f'{E}/rigclient/')
    for q in ('client.py','__init__.py','core.py','bench.py','server.py'): shutil.copy('rig/'+q,f'{E}/rig/rig/')
    for q in ('client.py','__init__.py','core.py','bench.py','server.py','grade.py'): shutil.copy('rig/'+q,f'{d}/tests/rig/')
    shutil.copy('docker/main.Dockerfile',E+'/Dockerfile'); shutil.copy('docker/rig.Dockerfile',E+'/rig/Dockerfile'); shutil.copy('docker/tests.Dockerfile',d+'/tests/Dockerfile'); shutil.copy('docker/RIG.md',E+'/workspace/RIG.md'); open(E+'/docker-compose.yaml','w').write(COMPOSE)
    for x in t.get('files',[]): shutil.copy(x,E+'/workspace/')
    def make(seed,dst,truth):
        k=A.draw(seed); k.setdefault('seed',seed); k.update(t.get('force',{}).get(str(seed),{})); A.build(dst,**k); tr=dst.replace('.json','.truth.json')
        if truth and truth!=tr: shutil.copy(tr,truth)
        if not truth: os.remove(tr)
    ids=list(range(len(t['seeds']))) 
    if film:
        os.makedirs(E+'/workspace/film'); shutil.copy(f"../assets/films/{n}/{p['film']['file']}",E+'/workspace/film/'); names=[]
        for i,s in enumerate(t['practice_seeds']): make(s,f'{E}/rig/specimen/practice-{i+1}.json',None); names.append(f'practice-{i+1}.json')
        json.dump(dict(setup=p['setup'],specimens=names,practice=True),open(E+'/rig/specimen/rig.json','w')); os.makedirs(d+'/tests/heldout')
        for i,s in enumerate(t['seeds']): make(s,f'{d}/tests/heldout/h{i+1}.json',f'{d}/tests/heldout/h{i+1}.truth.json')
        shutil.copy('docker/verify_program.py',d+'/tests/verify.py'); entry(f'oracles/{n}.py',d+'/solution/oracle.py'); open(d+'/solution/solve.sh','w').write('#!/bin/bash\nset -eu\ncp "$(dirname "$0")/oracle.py" /app/oracle.py\n')
    else:
        make(t['seeds'][0],f'{d}/tests/specimen.json',f'{d}/tests/specimen.truth.json'); shutil.copy(f'{d}/tests/specimen.json',E+'/rig/specimen/specimen.json'); json.dump(dict(setup=p['setup'],specimens=['specimen.json']),open(E+'/rig/specimen/rig.json','w'))
        shutil.copy('docker/verify_bench.py',d+'/tests/verify.py'); entry(f'oracles/{n}.py',d+'/solution/oracle.py'); open(d+'/solution/solve.sh','w').write('#!/bin/bash\nset -eu\ncd /app && python3 "$(dirname "$0")/oracle.py"\n')
    json.dump(p,open(d+'/tests/procedure.json','w'),indent=1); open(d+'/tests/test.sh','w').write('#!/bin/bash\nset -u\nexec python3 /tests/verify.py\n'); open(d+'/instruction.md','w').write(instruction(t,p)); open(d+'/task.toml','w').write(toml(t,p))
    for q in ('tests/test.sh','solution/solve.sh'): os.chmod(f'{d}/{q}',0o755)
    print(t['slug'],sum(os.path.getsize(os.path.join(r,f)) for r,_,F in os.walk(d) for f in F)//1024,'KB')
def entry(src,dst):
    c=open(src).read()
    if "__name__=='__main__'" not in c: c=c.rstrip('\n')+"\nif __name__=='__main__':\n    from rig import Rig; r=Rig(); run(r); r.submit(getattr(r,'findings',{}),getattr(r,'condition','intact'))\n"
    open(dst,'w').write(c)
if __name__=='__main__':
    for t in T:
        if len(sys.argv)<2 or t['slug'] in sys.argv[1:]: pack(dict(t,heldout=len(t['seeds']),practice=len(t.get('practice_seeds',[]))))
