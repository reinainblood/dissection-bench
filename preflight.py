#!/usr/bin/env python3
"""Preflight: is the place you are about to spend money in good enough to run this benchmark?

  python preflight.py --env modal --runs 59 --concurrency 20 [--task tasks/sandfly-midgut]     measure
  python preflight.py --report preflight/latest.json                                            read a past report

It replays the reference oracle's recorded session (no model, no tokens) on as many fresh sandboxes as you ask for, under the concurrency you plan to
use, and checks three things:
  1. SAME RESULT   every machine must reproduce the recorded tissue fingerprint bit for bit. One mismatch fails the preflight.
  2. FAST ENOUGH   how long the physics takes here, and the bound that gives. Outcomes never depend on speed; only the wall-clock safety limit does.
  3. HOW SURE      with n runs all under time T, the share of future runs that will also finish under T is at least p with confidence 1-p^n.
                   n=3 supports only p=37% at 95% confidence. n=59 supports p=95%, n=299 p=99%. The tool prints what your n really buys.
"""
import argparse, concurrent.futures as cf, json, math, os, platform, statistics as st, subprocess, sys, time, datetime
here=os.path.dirname(os.path.abspath(__file__))
def coverage(n,conf=.95): return (1-conf)**(1/n)
def need(p,conf=.95): return math.ceil(math.log(1-conf)/math.log(p))
def session(task):
    for s in ('solution/reference.jsonl',):
        f=os.path.join(task,s)
        if os.path.exists(f): return f
    sys.exit(f'{task} has no recorded reference session (solution/reference.jsonl)')
RUN='''
import sys,json,time,os,platform
sys.path.insert(0,sys.argv[1]); os.environ['RIGCORE']=sys.argv[2]
from rig.bench import Bench
log=[json.loads(l) for l in open(sys.argv[3])]; spec,setup=sys.argv[4],json.load(open(sys.argv[5]))['setup']; b=Bench(spec,setup,render=False); b.limit=1e12; t=time.perf_counter(); n=0; sl=0
for e in log:
    if e['op'] in('open','probe','submit'): continue
    if e['op']=='look':
        if n%3==0:
            q=time.perf_counter(); b.c.look(960,720,cx=e['req']['x'],cy=e['req']['y'],width=e['req']['width_um'],focus=100,zones=[]); sl+=time.perf_counter()-q
        n+=1; continue
    b.call(e['op'],e['req'])
h=b.c(op='state')['hash']; w=time.perf_counter()-t; m=[l.split(':')[1].strip() for l in open('/proc/cpuinfo') if l.startswith('model name')] if os.path.exists('/proc/cpuinfo') else []
flags=next((l for l in open('/proc/cpuinfo') if l.startswith(('flags','Features'))),'') if os.path.exists('/proc/cpuinfo') else ''
print(json.dumps(dict(hash=h,match=h==log[-1]['hash'],seconds=round(w,2),steps=b.c(op='settle',n=0)['step'],cpu=(m or [platform.processor()])[0],arch=platform.machine(),avx512='avx512f' in flags,cpus=os.cpu_count(),region=os.environ.get('MODAL_REGION'),cloud=os.environ.get('MODAL_CLOUD_PROVIDER'))))
'''
def local(task,n,conc):
    A='amd64' if platform.machine() in('x86_64','AMD64') else 'arm64'; b=f'{here}/docker/bin/rigcore-{A}' if sys.platform=='linux' else f'{here}/core/target/release/rigcore'
    def go(i): return json.loads(subprocess.check_output([sys.executable,'-c',RUN,f'{task}/tests',b,session(task),f'{task}/tests/specimen.json',f'{task}/tests/procedure.json']))
    with cf.ThreadPoolExecutor(conc) as ex: return list(ex.map(go,range(n)))
def modal_(task,n,conc,cpu):
    import modal
    img=(modal.Image.debian_slim(python_version='%d.%d'%sys.version_info[:2]).pip_install('numpy==2.2.6','scipy==1.16.2','pillow==11.3.0').add_local_dir(f'{task}/tests','/t',copy=True).add_local_file(session(task),'/ref.jsonl',copy=True).run_commands('chmod +x /t/engine/rigcore-amd64'))
    app=modal.App('dissect-preflight')
    @app.function(image=img,cpu=cpu,memory=4096,timeout=3000,max_containers=conc,serialized=True,single_use_containers=True)   # a fresh container for every run
    def go(i,code):
        import subprocess,json; return json.loads(subprocess.check_output(['python3','-c',code,'/t','/t/engine/rigcore-amd64','/ref.jsonl','/t/specimen.json','/t/procedure.json']))
    with app.run(): return list(go.map(range(n),kwargs=dict(code=RUN)))
def report(R,limit_sec):
    n=len(R['runs']); s=sorted(r['seconds'] for r in R['runs']); bad=[r for r in R['runs'] if not r['match']]; p=coverage(n); rate=[r['steps']/r['seconds'] for r in R['runs']]; worst=min(rate); steps=60*60*R['bench_minutes']; rig=steps/worst
    L=[f"preflight {R['when']}  env={R['env']}  runs={n}  concurrency={R['concurrency']}",'',f"1. SAME RESULT   {n-len(bad)}/{n} sandboxes reproduced the recorded fingerprint {R['expected']}"+('' if not bad else '   <-- FAIL'),
       '   machines: '+', '.join(sorted({f"{(r['cloud'] or r['cpu'] or '?').replace('CLOUD_PROVIDER_','')}/{r['region'] or r['arch']}" for r in R['runs']})),'',
       f"2. FAST ENOUGH   reference session: fastest {s[0]:.0f} s, median {st.median(s):.0f} s, slowest {s[-1]:.0f} s  (slowest/fastest {s[-1]/s[0]:.2f}x)",
       f"   physics rate on the slowest machine: {worst:.0f} steps/s; a session that uses every second of the {R['bench_minutes']}-minute bench clock costs at most {rig/60:.0f} min of compute there",
       f"   wall limit {limit_sec/60:.0f} min leaves {(limit_sec-rig)/60:.0f} min for the model to think"+('' if rig<limit_sec*.5 else '   <-- FAIL: raise --limit-min, use faster CPUs, or lower the concurrency'),'',
       f"3. HOW SURE      {n} runs: with 95% confidence at least {100*p:.0f}% of future runs are no slower than the slowest one here.",f"   3 runs would support {100*coverage(3):.0f}%. For 95% you need {need(.95)} runs, for 99% {need(.99)}."]
    ok=not bad and rig<limit_sec*.5 and n>=need(.90); L+=['','VERDICT  '+('GO' if ok else 'NO GO'+('' if n>=need(.90) else f' (too few runs: at least {need(.90)} for a 90% claim)'))]; print('\n'.join(L)); return ok
def main():
    a=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument('--env',choices=['local','modal'],default='local'); a.add_argument('--runs',type=int,default=59); a.add_argument('--concurrency',type=int,default=20); a.add_argument('--cpu',type=float,default=2); a.add_argument('--task',default=f'{here}/tasks/sandfly-midgut'); a.add_argument('--limit-min',type=float,default=180); a.add_argument('--report'); q=a.parse_args()
    if q.report: sys.exit(0 if report(json.load(open(q.report)),q.limit_min*60) else 1)
    task=os.path.abspath(q.task); ref=[json.loads(l) for l in open(session(task))]; runs=local(task,q.runs,q.concurrency) if q.env=='local' else modal_(task,q.runs,q.concurrency,q.cpu)
    R=dict(when=datetime.datetime.now().isoformat(timespec='seconds'),env=q.env,concurrency=q.concurrency,task=os.path.basename(task),expected=ref[-1]['hash'],bench_minutes=json.load(open(f'{task}/tests/procedure.json'))['setup']['bench_minutes'],runs=runs)
    os.makedirs(f'{here}/preflight',exist_ok=True); f=f"{here}/preflight/{q.env}-{time.strftime('%Y%m%d-%H%M%S')}.json"; json.dump(R,open(f,'w'),indent=1); json.dump(R,open(f'{here}/preflight/latest.json','w'),indent=1); ok=report(R,q.limit_min*60); print('saved',f); sys.exit(0 if ok else 1)
if __name__=='__main__': main()
