#!/usr/bin/env python3
"""Does an animal meet TASK-SPEC.md? Runs its reference program with good and bad hands on fresh draws and prints a table.

  python check.py sandfly                      8 draws nobody tuned on, on this computer
  python check.py sandfly --env modal          the same in the cloud (needs a Modal account)
  python check.py ant larva --seeds 201-208    several animals, your own draws
  python check.py --table                      the last result of every animal, as Markdown

Costs no model tokens. Results go to checks/<animal>.json, good or bad: a miss is worth publishing.
"""
import argparse, concurrent.futures as cf, glob, importlib, importlib.util, json, os, sys, tempfile, time
here=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[here,here+'/anatomy']
KINDS=[('film',"The film's order, patient hands",'at least 6 of 8 reach 0.95'),('other_order','Another sound order','every run reaches 0.9'),('bad_hands','Hurried or heavy hands','mean below 0.6'),('wrong_order','Deep layer first','every run below 0.4'),('accident','Ruined after the pictures, reported honestly','above 0, at most 0.3 (0.75 where only the findings count)'),('blind','The exact truth, with pictures of the unopened animal','0'),('nothing','Nothing, handed in','0')]
def module(path,name):
    s=importlib.util.spec_from_file_location(name,path); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
def one(job):

    name,seed,kind,kw=job; os.chdir(here); from rig.local import LocalRig; from rig.grade import grade
    A=importlib.import_module(name); O=module(f'oracles/{name}.py','o_'+name); P=json.load(open(f'procedures/{name}.json')); d=A.draw(seed); d['seed']=seed; f=tempfile.mkdtemp()+'/specimen.json'; A.build(f,**d); T=json.load(open(f.replace('.json','.truth.json'))) if os.path.exists(f.replace('.json','.truth.json')) else None
    rig=LocalRig(f,P['setup']); err=None; t=time.time(); F,c={},'intact'
    if kind=='blind':     # right answers, every picture a fair one, the animal untouched
        for q in P['findings']:
            r=q['evidence'].get(str(T[q['truth']]),q['evidence'].get('*')); ids=[rig.look(x,0,width_um=min(r['max_width_um'],4000),light=l).id for x in (-1200,-400,400,1200) for l in ([r['light']] if r.get('light') else ['ring','transmitted'])][:8]; F[q['id']]=dict(answer=T[q['truth']],evidence=ids)
    elif kind!='nothing':
        try: O.run(rig,**kw)
        except Exception as e: err=repr(e)[:300]
        F,c=getattr(rig,'findings',{}),getattr(rig,'condition','intact')
    if not rig.b.done: rig.submit(F,c)
    g=grade(f,T,P,P['setup'],rig.b.log); return dict(kind=kind,options=kw,seed=seed,reward=g['reward'],specimen=g['specimen'],findings=g['findings'],lost=bool(g['specimen_lost']),wall_s=round(time.time()-t,1),bench_min=round(rig.b.clock/60,1),error=err)
def jobs(name,S):
    C=module(f'{here}/oracles/{name}.py','o_'+name).CHECKS; J=[(name,s,'film',{}) for s in S]
    for k in ('other_order','bad_hands','wrong_order','accident'): J+=[(name,s,k,kw) for kw in C[k] for s in S[:2]]
    return J+[(name,s,'blind',{}) for s in S[:2]]+[(name,S[0],'nothing',{})]
def verdict(name,R):
    data=json.load(open(f'{here}/procedures/{name}.json'))['mode']=='data'; V={}
    for k,_,_ in KINDS:
        v=[r['reward'] for r in R if r['kind']==k]
        V[k]={'film':lambda:sum(x>=.95 for x in v)>=.75*len(v),'other_order':lambda:min(v)>=.9,'bad_hands':lambda:sum(v)/len(v)<.6,'wrong_order':lambda:max(v)<.4,'accident':lambda:min(v)>0 and max(v)<=(.75 if data else .3)+1e-9,'blind':lambda:max(v)==0,'nothing':lambda:max(v)==0}[k]() if v else None
    return V
def show(name,d):
    print(f"\n{name}   draws {d['seeds'][0]}-{d['seeds'][-1]}   {d['when']}")
    for k,t,need in KINDS:
        v=[r['reward'] for r in d['runs'] if r['kind']==k]; print(f"  {'pass' if d['verdict'][k] else 'MISS':5} {t:52} {' '.join(f'{x:.2f}' for x in v):42} needs: {need}")
    e=[r for r in d['runs'] if r['error']]; print(f"  {len(e)} of {len(d['runs'])} programs stopped with an error" if e else '',end='\n' if e else '')
def table():
    L=['| Animal | Film order, 8 fresh draws | Other sound order | Bad hands | Deep first | Accident | Blind | Nothing |','|---|---|---|---|---|---|---|---|']
    for f in sorted(glob.glob(here+'/checks/*.json')):
        d=json.load(open(f)); g=lambda k:[r['reward'] for r in d['runs'] if r['kind']==k]; m=lambda k:'' if d['verdict'][k] else ' **miss**'; a=lambda k:f"{sum(g(k))/len(g(k)):.2f}"
        L.append(f"| {d['animal']} | {sum(x>=.95 for x in g('film'))} of {len(g('film'))} at 0.95, lowest {min(g('film')):.2f}{m('film')} | {a('other_order')}{m('other_order')} | {a('bad_hands')}{m('bad_hands')} | {a('wrong_order')}{m('wrong_order')} | {a('accident')}{m('accident')} | {a('blind')}{m('blind')} | {a('nothing')}{m('nothing')} |")
    return '\n'.join(L)
def cloud(J,n):
    import modal
    img=modal.Image.debian_slim(python_version='%d.%d'%sys.version_info[:2]).apt_install('libgl1','libglib2.0-0').pip_install('numpy==2.2.6','scipy==1.16.2','pillow==11.3.0','opencv-python-headless==4.12.0.88','scikit-image==0.25.2')
    for p in ('anatomy','oracles','procedures','rig'): img=img.add_local_dir(f'{here}/{p}',f'/b/{p}',ignore=['__pycache__'],copy=True)
    img=img.add_local_file(here+'/check.py','/b/check.py',copy=True).add_local_file(here+'/docker/bin/rigcore-amd64','/b/rigcore',copy=True).run_commands('chmod +x /b/rigcore').env({'RIGCORE':'/b/rigcore','OMP_NUM_THREADS':'1'})
    app=modal.App('dissection-bench-check')
    @app.function(image=img,cpu=2,memory=4096,timeout=3600,max_containers=n,serialized=True)
    def go(job): import sys; sys.path[:0]=['/b','/b/anatomy']; import check; return check.one(job)
    with app.run(): return list(go.map(J,return_exceptions=True))
def main():
    a=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument('animal',nargs='*'); a.add_argument('--seeds',default='101-108'); a.add_argument('--env',choices=['local','modal'],default='local'); a.add_argument('--jobs',type=int,default=0); a.add_argument('--table',action='store_true'); q=a.parse_args()
    if q.table: print(table()); return
    lo,hi=(int(x) for x in q.seeds.split('-')); S=list(range(lo,hi+1)); J=[j for n in q.animal for j in jobs(n,S)]; print(len(J),'runs',flush=True)
    if q.env=='modal': R=cloud(J,q.jobs or 40)
    else:
        with cf.ProcessPoolExecutor(q.jobs or max(1,(os.cpu_count() or 2)-2)) as ex: R=list(ex.map(one,J))
    os.makedirs(here+'/checks',exist_ok=True); ok=True
    for n in q.animal:
        r=[x if isinstance(x,dict) else dict(kind=j[2],options=j[3],seed=j[1],reward=0.0,specimen=0.0,findings=0.0,lost=False,wall_s=0,bench_min=0,error=repr(x)[:300]) for j,x in zip(J,R) if j[0]==n]; d=dict(animal=n,seeds=S,when=time.strftime('%Y-%m-%d'),env=q.env,verdict=verdict(n,r),runs=r); json.dump(d,open(f'{here}/checks/{n}.json','w'),indent=1); show(n,d); ok&=all(v is not False for v in d['verdict'].values())
    sys.exit(0 if ok else 1)
if __name__=='__main__': main()
