"""A reference run on the site, same player, no reasoning: python site_ref.py <task dir> <film.mp4 made by replay.py> <id> "<label>" """
import json,os,sys,subprocess
here=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,here); os.environ.setdefault('RIGCORE','/tmp/rigbuild/release/rigcore'); from rig.grade import grade
def main(task,film,rid,label):
    site=here+'/../site'; T=task+'/tests/'; p=json.load(open(T+'procedure.json')); L=[json.loads(l) for l in open(task+'/solution/reference.jsonl')]; tl=json.load(open(film.replace('.mp4','.timeline.json'))); assert tl['fingerprint']==L[-1]['hash']
    mp4=f'{site}/media/{rid}.mp4'; subprocess.run(['ffmpeg','-y','-loglevel','error','-i',film,'-vf','scale=1120:-2','-c:v','libx264','-preset','slow','-crf','27','-pix_fmt','yuv420p','-movflags','+faststart',mp4],check=True); subprocess.run(['ffmpeg','-y','-loglevel','error','-ss','2','-i',mp4,'-frames:v','1','-vf','scale=960:-2','-q:v','4',mp4.replace('.mp4','.jpg')],check=True)
    at={q['i']:q for q in tl['timeline']}; g=grade(T+'specimen.json',json.load(open(T+'specimen.truth.json')),p,p['setup'],L,trace=True); ev=[dict(t=0,k='say',n=0,x='This is the reference program, not a model. It sees the same pictures and arm readings and nothing else. The order of work is the one in the film.')]; n=0
    for e in L:
        if e['i'] in at: n+=1; d=dict(t=at[e['i']]['start'],e=at[e['i']]['end'],k='call',n=n,f=e['op'],a=e['req'],clock=e['clock']); d.update({'image':e['image']} if 'image' in e else {}); ev.append(d)
    out=dict(id=rid,model=label,task=os.path.basename(task),title=open(task+'/instruction.md').readline().strip('# \n'),video=f'media/{rid}.mp4',duration=tl['duration'],speed=tl['speed'],fingerprint=tl['fingerprint'],events=ev,trace=[dict(v=at[q['i']]['end'],integrity=q['integrity'],steps=q['steps']) for q in g.pop('timeline') if q['i'] in at],report=g,steps=[dict(id=s['id'],title=s['title'],weight=s['weight']) for s in p['steps']],turns=n,minutes=None,bench_minutes=round(L[-1]['clock']/60,1))
    json.dump(out,open(f'{site}/data/{rid}.json','w'),separators=(',',':')); print(rid,g['reward'],round(tl['duration']),'s',os.path.getsize(mp4)//1024,'KB')
if __name__=='__main__': main(*sys.argv[1:5])
