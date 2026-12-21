"""The film task on the site: one program on its five held-out specimens, side by side.
python site_film.py <trial dir> <film task dir> <id> "<label>"     open-weights runs only"""
import json, os, sys, glob, concurrent.futures as cf
here=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,here); os.environ.setdefault('RIGCORE','/tmp/rigbuild/release/rigcore')
import replay; from rig.grade import grade; from site_run import OPEN
def one(a):
    k,spec,log,p,out=a; L=[json.loads(l) for l in open(log)]; g=grade(spec,json.load(open(spec.replace('.json','.truth.json'))),p,p['setup'],L)
    if not os.path.exists(out.replace('.mp4','.timeline.json')): replay.film(spec,p['setup'],L,out,every=20,w=560,h=420,still=10,crf=28)
    return dict(k=k,reward=g['reward'],specimen=g['specimen'],findings=g['findings'],steps=len(g['steps_held']),of=len(p['steps']),calls=len(L),minutes=round(L[-1]['clock']/60,1),answers=[(f['id'],f['answer'],f['correct']>=1) for f in g['finding_detail']])
def transcript(trial,site,rid):
    """the whole session as the solver had it: thoughts, calls, results, pictures, in order"""
    from PIL import Image
    ev=[]; os.makedirs(f'{site}/media/{rid}',exist_ok=True)
    for e in map(json.loads,open(trial+'/agent/trajectory.jsonl')):
        if e['kind']=='model':
            if (e.get('reasoning') or '').strip(): ev.append(dict(k='think',n=e['turn'],x=e['reasoning'].strip()))
            if (e.get('text') or '').strip(): ev.append(dict(k='say',n=e['turn'],x=e['text'].strip()))
        elif e['kind']=='tool':
            a=e.get('arguments') or {}; d=dict(k='call',n=e['turn'],f=e['name'],a=dict(command=str(a.get('command',''))[:4000]) if e['name']=='shell' else a,out=str(e.get('result') or e.get('error') or '')[:1200])
            if e.get('image'): im=Image.open(f"{trial}/agent/{e['image']}").convert('RGB'); im.thumbnail((440,440)); f=f'media/{rid}/{len(ev):04d}.jpg'; im.save(f'{site}/{f}',quality=58); d['img']=f
            ev.append(d)
    json.dump(ev,open(f'{site}/data/{rid}.log.json','w'),separators=(',',':')); return len(ev)
def main(trial,task,rid,label):
    assert label.startswith(OPEN),'only open-weights runs go on the site'
    site=os.path.join(here,'..','site'); p=json.load(open(task+'/tests/procedure.json')); S=sorted(x for x in glob.glob(task+'/tests/heldout/*.json') if not x.endswith('.truth.json')); J=[(k+1,s,f'{trial}/verifier/heldout-{k+1}.jsonl',p,f'{site}/media/{rid}-{k+1}.mp4') for k,s in enumerate(S)]
    with cf.ProcessPoolExecutor(5) as ex: R=list(ex.map(one,J))
    tr=[json.loads(l) for l in open(trial+'/agent/trajectory.jsonl')]; prog=open(trial+'/artifacts/app/oracle.py').read(); open(f'{site}/data/{rid}.py.txt','w').write(prog)
    transcript(trial,site,rid)
    json.dump(dict(id=rid,model=label,task=os.path.basename(task),title=open(task+'/instruction.md').readline().strip('# \n'),runs=R,reward=round(sum(r['reward'] for r in R)/len(R),4),lines=prog.count('\n'),turns=max(e.get('turn',0) for e in tr),minutes=round(tr[-1]['t']/60),practice=sum(e.get('name')=='new_specimen' for e in tr if e['kind']=='tool')),open(f'{site}/data/{rid}.json','w'),indent=1); print(rid,[r['reward'] for r in R],prog.count('\n'),'lines')
if __name__=='__main__': main(*sys.argv[1:5])
