"""Turn one open-weights run into what the site shows: a filmed replay, the model's own words and calls tied to video time, the verifier's readings.
python site_run.py <trial dir> <task dir> <id> <model label>      Refuses anything that is not from the plain loop's open-weights list."""
import json, os, sys, glob, shutil, re
here=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,here); os.environ.setdefault('RIGCORE','/tmp/rigbuild/release/rigcore')
from rig.grade import grade
import replay
OPEN=('Kimi','DeepSeek','Inkling')
def main(trial,task,rid,label,every=8):
    assert label.startswith(OPEN),'only open-weights runs go on the site'
    site=os.path.join(here,'..','site'); traj=[json.loads(l) for l in open(glob.glob(trial+'/agent/trajectory.jsonl')[0])]; L=[json.loads(l) for l in open(glob.glob(trial+'/verifier/bench.jsonl')[0])]; T=task+'/tests/'; p=json.load(open(T+'procedure.json')); spec=T+'specimen.json'; truth=json.load(open(T+'specimen.truth.json'))
    mp4=f'{site}/media/{rid}.mp4'; tl=mp4.replace('.mp4','.timeline.json')
    every=int(every) or max(8,4*round(L[-1]['clock']/200))   # 0: about 100 s of motion whatever the session took
    if not os.path.exists(tl): replay.film(spec,p['setup'],L,mp4,every=int(every),w=960,h=720,crf=28,still=max(8,min(26,1100//max(1,sum(e['op']=='look' for e in L)))))
    TL=json.load(open(tl)); at={q['i']:q for q in TL['timeline']}; g=grade(spec,truth,p,p['setup'],L,trace=True); ev=[]; k=1; vt=0.0
    by={round(e['clock'],1):e['i'] for e in L}
    # calls made from the solver's own scripts carry no bench time in the transcript. The log has them in order, so each script gets the stretch of
    # requests between its neighbours; several scripts in one stretch share it by how long each of them ran
    clk=re.compile(r'"bench_seconds_used": ([\d.]+)'); K=[]; prev=0.0
    for n,e in enumerate(traj):
        d=e['t']-prev; prev=e['t']
        if e['kind']!='tool': continue
        m=clk.search(e.get('result') or '') if e['name']!='shell' else None; i=by.get(float(m[1])) if m else None
        K.append([n,i,d,e['name']=='shell' and bool(re.search(r'rig|\.py',str((e.get('arguments') or {}).get('command',''))))])
    span={}; sclk={}; last=0; k0=0; ids=sorted(at)
    for j in range(len(K)+1):
        if j<len(K) and K[j][1] is None: continue
        nxt=K[j][1] if j<len(K) else ids[-1]+1; S=[q for q in K[k0:j] if q[3]]; ops=[i for i in ids if last<i<nxt]; W=sum(q[2] for q in S) or 1; c=0.0
        for q in S:
            x=ops[int(round(c/W*len(ops))):int(round((c+q[2])/W*len(ops)))]; c+=q[2]
            if x: span[q[0]]=(at[x[0]]['start'],at[x[-1]]['end']); sclk[q[0]]=next(o['clock'] for o in L if o['i']==x[-1])
        if j<len(K): last=K[j][1]; k0=j+1
    for n,e in enumerate(traj):
        if e['kind']=='model':
            if e['reasoning'].strip(): ev.append(dict(t=vt,k='think',n=e['turn'],x=e['reasoning'].strip()))
            if e['text'].strip(): ev.append(dict(t=vt,k='say',n=e['turn'],x=e['text'].strip()))
        elif e['kind']=='tool':
            r=e.get('result') or e.get('error') or ''; m=re.search(r'"bench_seconds_used": ([\d.]+)',r); i=by.get(float(m[1])) if m else None; a=e.get('arguments') or {}
            if i is not None and i in at: vt=at[i]['start']; end=at[i]['end']
            elif n in span: vt,end=span[n]
            else: end=vt
            d=dict(t=round(vt,2),e=round(end,2),k='call',n=e['turn'],f=e['name'],a=a if e['name']!='shell' else dict(command=str(a.get('command',''))[:1500]))
            try:
                q=json.loads(r); arm=q.get('arms',{}); d['r']={s:{x:arm[s][x] for x in('pull_mN','peak_pull_mN','gripping','gap_um','touching','slipped') if x in arm[s]} for s in arm if not arm[s].get('parked')}; d['clock']=q.get('bench_seconds_used'); 
                for x in('image','surface_z','cut_something','gripped','through_tissue'):
                    if x in q: d[x]=q[x]
            except Exception: d['out']=r[:900]
            if n in sclk: d['clock']=sclk[n]
            if e.get('image'):
                from PIL import Image; im=Image.open(os.path.join(glob.glob(trial+'/agent')[0],e['image'])); im.thumbnail((720,720)); os.makedirs(f'{site}/media/{rid}',exist_ok=True); f=f'media/{rid}/{len(ev):04d}.jpg'; im.save(f'{site}/{f}',quality=72); d['img']=f
            ev.append(d); vt=max(vt,end)
    tr=[dict(v=at[q['i']]['end'],integrity=q['integrity'],steps=q['steps']) for q in g.pop('timeline') if q['i'] in at]; out=dict(id=rid,model=label,task=os.path.basename(task),title=open(task+'/instruction.md').readline().strip('# \n'),video=f'media/{rid}.mp4',duration=TL['duration'],speed=TL['speed'],fingerprint=TL['fingerprint'],events=ev,trace=tr,report=g,steps=[dict(id=s['id'],title=s['title'],weight=s['weight']) for s in p['steps']],turns=max((e.get('turn',0) for e in traj),default=0),minutes=round(traj[-1]['t']/60,1),usage=traj[-1].get('usage'),bench_minutes=round(L[-1]['clock']/60,1))
    import subprocess; subprocess.run(['ffmpeg','-y','-loglevel','error','-ss','2','-i',mp4,'-frames:v','1','-vf','scale=960:-2','-q:v','4',mp4.replace('.mp4','.jpg')],check=True)
    json.dump(out,open(f'{site}/data/{rid}.json','w'),separators=(',',':')); print(rid,round(TL['duration'],1),'s video',len(ev),'events',os.path.getsize(mp4)//1024,'KB video')
if __name__=='__main__': main(*sys.argv[1:6])
