"""Task type A: run the submitted program on specimens it has never seen, each on its own bench, then grade every session like a live one."""
import json, os, stat, signal, sys, subprocess, time, socket, concurrent.futures as cf, glob, shutil; sys.path.insert(0,'/tests'); os.environ['RIGCORE']='/tests/rigcore'
from rig.grade import grade
out='/logs/verifier'; os.makedirs(out,exist_ok=True); os.chmod(out,0o700); proc=json.load(open('/tests/procedure.json')); specs=sorted(p for p in glob.glob('/tests/heldout/*.json') if not p.endswith('.truth.json')); prog='/app/oracle.py'; WALL=float(os.environ.get('PROGRAM_WALL_SEC','1500'))
def hand_over(src,dst):
    """copy what was handed in as plain files. Links are dropped, never followed: this runs as root next to the answers"""
    os.makedirs(dst); left=200*2**20
    for d,dirs,files in os.walk(src,followlinks=False):
        dirs[:]=[q for q in dirs if not os.path.islink(os.path.join(d,q))]; r=os.path.relpath(d,src); os.makedirs(os.path.join(dst,r),exist_ok=True)
        for f in files:
            p=os.path.join(d,f)
            try: fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
            except OSError: continue
            with os.fdopen(fd,'rb') as h:
                st=os.fstat(h.fileno())
                if not stat.S_ISREG(st.st_mode) or st.st_nlink>1 or st.st_size>left: continue
                left-=st.st_size; open(os.path.join(dst,r,f),'wb').write(h.read())
def one(k):
    sp=specs[k]; d=f'/tests/run/{k}'; os.makedirs(d,exist_ok=True); os.symlink(sp,d+'/specimen.json'); json.dump(dict(setup=proc['setup'],specimens=['specimen.json']),open(d+'/rig.json','w')); port=8901+k
    env=dict(os.environ,PYTHONPATH='/tests',RIG_LOG=d+'/log',RIG_PORT=str(port)); s=subprocess.Popen([sys.executable,'-m','rig.server',d],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    for _ in range(200):
        try: socket.create_connection(('127.0.0.1',port),1).close(); break
        except OSError: time.sleep(.1)
    w=f'/home/solver/{k}'; hand_over('/app',w); subprocess.run(['chown','-R','solver',w]); t=time.time(); err=''
    q=subprocess.Popen(['su','solver','-s','/bin/sh','-c',f'cd {w} && RIG_URL=http://127.0.0.1:{port} exec python3 oracle.py'],stdout=open(d+'/out','w'),stderr=subprocess.STDOUT,env=dict(PATH=os.environ['PATH'],OMP_NUM_THREADS='1'),start_new_session=True)
    try: err=f'exit {q.wait(WALL)}'
    except subprocess.TimeoutExpired: err=f'stopped after {WALL:.0f} s of wall time'
    try: os.killpg(q.pid,signal.SIGKILL)
    except ProcessLookupError: pass
    err+='\n'+open(d+'/out',errors='replace').read()[-3000:]
    s.terminate(); s.wait(); log=[json.loads(l) for l in open(d+'/log/bench.jsonl')]; shutil.copy(d+'/log/bench.jsonl',f'{out}/heldout-{k+1}.jsonl')
    g=grade(sp,json.load(open(sp.replace('.json','.truth.json'))),proc,proc['setup'],log); g.update(heldout=k+1,program=err,wall_seconds=round(time.time()-t,1)); return g
if not os.path.isfile(prog) or os.path.islink(prog): R=[]; print('no /app/oracle.py was handed in')
else:
    with cf.ThreadPoolExecutor(max(1,min(len(specs),(os.cpu_count() or 2)-1))) as ex: R=list(ex.map(one,range(len(specs))))
bad=[g for g in R if g.get('infrastructure_error')]; reward=round(sum(g['reward'] or 0 for g in R)/max(1,len(specs)),4); json.dump(dict(reward=reward,specimens=R),open(out+'/report.json','w'),indent=1)
for g in R: print(json.dumps({k:g.get(k) for k in('heldout','reward','specimen','findings','steps_held','target_integrity','layer_multiplier','specimen_lost','wall_seconds','program')}))
if bad: print('INFRASTRUCTURE ERROR, no reward written'); sys.exit(3)
open(out+'/reward.txt','w').write(str(reward))
