"""Task type B: replay the one session the rig recorded, measure the tissue, write the reward."""
import json, os, sys, shutil; os.environ['RIGCORE']='/tests/rigcore'; sys.path.insert(0,'/tests')
from rig.grade import grade
out='/logs/verifier'; os.makedirs(out,exist_ok=True); proc=json.load(open('/tests/procedure.json')); truth=json.load(open('/tests/specimen.truth.json')); p='/rig/log/bench.jsonl'
log=[json.loads(l) for l in open(p)] if os.path.exists(p) else None
if log is None: r=dict(reward=None,infrastructure_error='the rig left no log')
else: r=grade('/tests/specimen.json',truth,proc,proc['setup'],log)
json.dump(r,open(out+'/report.json','w'),indent=1); print(json.dumps(r,indent=1)[:6000])
if os.path.exists(p): shutil.copy(p,out+'/bench.jsonl')
if r.get('infrastructure_error'): print('INFRASTRUCTURE ERROR, no reward written:',r['infrastructure_error']); sys.exit(3)
open(out+'/reward.txt','w').write(str(r['reward']))
