"""Deterministic grading. Replays the bench log in a fresh engine and measures the tissue. No model, no text matching beyond fixed choices."""
import json, numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from .bench import Bench, COST, read_findings
class Tissue:
    def __init__(s,spec,truth):
        d=json.load(open(spec)); s.org=np.array(d['organ']); s.feat=np.array(d['feat']); s.bi=np.array(d['bi']); s.bj=np.array(d['bj']); s.x0=np.array(d['x'],float).reshape(-1,3); s.r=np.array(d['r']); s.names=[o['name'] for o in d['organs']]; s.n=len(s.org); s.T=truth
    def ids(s,o): o=[o] if isinstance(o,str) else o; return np.isin(s.org,[s.names.index(q) for q in o])
    def update(s,c): x,d,p,a=c.dump(); s.x=x.astype(float); s.d=d; s.pin=p; s.al=a.astype(bool); s._cc={}; s.fr=None
    def comp(s,mask=None,key=None):
        k=key or 'all'
        if k in s._cc: return s._cc[k]
        m=s.al if mask is None else s.al&mask[s.bi]&mask[s.bj]; g=coo_matrix((np.ones(m.sum()),(s.bi[m],s.bj[m])),shape=(s.n,s.n)); s._cc[k]=connected_components(g,False)[1]; return s._cc[k]
    def main(s,o):
        """particles of organ set o that hang together as its largest piece, held by o's own bonds"""
        m=s.ids(o); key='o:'+'|'.join([o] if isinstance(o,str) else o); l=s.comp(m,key)[m]; b=np.bincount(l) if len(l) else np.array([0]); out=np.zeros(s.n,bool); idx=np.nonzero(m)[0]; out[idx[l==b.argmax()]]=True; return out
    def integrity(s,o): m=s.ids(o); k=s.main(o); return float((k&(s.d<1)).sum()/max(1,m.sum()))
    def crushed(s,o): m=s.ids(o); return float((s.d[m]>=1).mean())
    def torn(s,o): m=s.ids(o); b=m[s.bi]&m[s.bj]; return float(1-s.al[b].mean()) if b.any() else 0.0
    def harm(s,o): return max(s.crushed(o),s.torn(o))
    def separated(s,a,b): l=s.comp(); A=s.main(a); B=s.main(b); return bool(len(np.intersect1d(l[A],l[B]))==0)
    def parted(s,a,b):
        """a and b no longer hold together through their own tissue (a gut still running between them does not count)"""
        m=s.ids(a)|s.ids(b); l=s.comp(m,'p:'+str(a)+str(b)); return bool(len(np.intersect1d(l[s.main(a)],l[s.main(b)]))==0)
    def joint(s,a,b):
        """share of the original direct bonds between a and b that still hold"""
        A=s.ids(a); B=s.ids(b); m=(A[s.bi]&B[s.bj])|(B[s.bi]&A[s.bj]); return float(s.al[m].mean()) if m.any() else 0.0
    def fraction_off(s,a,b): l=s.comp(); B=s.main(b); r=np.bincount(l[B]).argmax(); m=s.ids(a); return float((l[m]!=r).mean())
    def foreign(s,o,ignore=()): l=s.comp(); A=s.main(o); r=np.bincount(l[A]).argmax(); same=(l==r)&~s.ids(o); same&=~s.ids(list(ignore)) if ignore else True; return int(same.sum())
    def in_zone(s,o,z): A=s.main(o); p=s.x[A]; return float((np.hypot(p[:,0]-z['x'],p[:,1]-z['y'])<z['r']).mean())
    def covered(s,o,by,reach=1.2):
        from scipy.spatial import cKDTree
        A=s.main(o); B=s.ids(by); t=cKDTree(s.x[B][:,:2]); z=s.x[B][:,2]; p=s.x[A]; h=np.median(s.r)*2*reach; c=0
        for q,j in zip(p,t.query_ball_point(p[:,:2],h)): c+=bool(j) and z[j].max()>q[2]
        return c/max(1,len(p))
    def span(s,o):
        from scipy.spatial import ConvexHull
        p=s.x[s.main(o)][:,:2]; return float(ConvexHull(p).volume)/1e6 if len(p)>3 else 0.0
    def pinned(s,o): m=s.ids(o); return int(len(np.unique(s.pin[m&(s.pin>0)])))
OPS={'>=':lambda a,b:a>=b,'<=':lambda a,b:a<=b,'==':lambda a,b:a==b}
def test(t,p,zones):
    """predicate: ["all"|"any", ...] or [measure, args..., op, value]"""
    if p[0]=='all': return all(test(t,q,zones) for q in p[1:])
    if p[0]=='any': return any(test(t,q,zones) for q in p[1:])
    if p[0]=='not': return not test(t,p[1],zones)
    if p[0]=='parted': return t.parted(p[1],p[2])
    if p[0]=='separated': return t.separated(p[1],p[2])
    if p[0]=='in_zone': return t.in_zone(p[1],zones[p[2]])>=p[4]
    f=getattr(t,p[0]); return bool(OPS[p[-2]](f(*p[1:-2]),p[-1]))
def shown(e,rule,truth,item):
    kind,name,px,n,*soft=item; v=e['vis'].get(name) if kind=='organ' else e['feat'].get(str(truth['feats'].get(name,-1)))
    return bool(v) and ((v[1]>=px and v[2]>=n) or bool(soft and v[0]>=soft[0]))
def framed(e,rule): return (not rule.get('light') or e['req']['light']==rule['light']) and e['req']['width_um']<=rule.get('max_width_um',1e9)
def evidence(E,rule,truth):
    """which of the cited pictures prove it: one that shows everything, or, unless the rule says `together`, several that do so between them"""
    E=[e for e in E if framed(e,rule)]; one=[e for e in E if all(shown(e,rule,truth,i) for i in rule['shows'])]
    if one or rule.get('together'): return one
    part=[[e for e in E if shown(e,rule,truth,i)] for i in rule['shows']]; return [e for e in E if any(e in p for p in part)] if all(part) else []
def evidence_ok(e,rule,truth):
    """does this logged picture really show the structure: on top, in focus, big enough, enough of it. Focus blur never spreads a point over more than
    about 8 px, so a large single structure may be a little soft: a fifth entry gives the visible area in px from which it passes out of focus"""
    return framed(e,rule) and all(shown(e,rule,truth,i) for i in rule['shows'])
MAX_PICTURES=8   # per question; printed in every instruction
def cites_of(a):
    c=(a if isinstance(a,dict) else {}).get('evidence') or []; c=[c] if isinstance(c,str) else (list(c) if isinstance(c,(list,tuple)) else []); return [x for x in dict.fromkeys(str(x) for x in c)][:MAX_PICTURES]
def citations(log):
    f=next((read_findings(e['req'].get('findings')) for e in log if e['op']=='submit'),None); return {c for a in f.values() for c in cites_of(a)} if isinstance(f,dict) else set()
def grade(spec,truth,proc,setup,log,trace=False):
    t=Tissue(spec,truth); b=Bench(spec,setup,render=False); zones=setup['zones']; t.update(b.c); steps={q['id']:q for q in proc['steps']}; seen={}; lost=None; viol=[]; prot=proc.get('protect',[]); base={q['organ']:0.0 for q in prot}; sub=None; tl=[]; pics={}; cited=citations(log); data=proc['mode']=='data'; gone={}; opened=0 if not proc.get('opened_when') else None
    if log and log[0]['op']=='open' and log[0]['hash']!=b.log[0]['hash']: return dict(reward=None,infrastructure_error='engine start state differs from the recorded one')
    for e in log:
        if e['op']=='open': continue
        if e['op']=='submit': sub=e['req']; h=b.c(op='state')['hash']; 
        if e['op']=='submit':
            if h!=e['hash']: return dict(reward=None,infrastructure_error='replay did not reproduce the recorded session',expected=e['hash'],got=h)
            break
        if e['op']=='look':   # what the picture shows is measured here, on the replayed tissue, not read from the log
            if e.get('hash') and b.c(op='state')['hash']!=e['hash']: return dict(reward=None,infrastructure_error='replay left the recorded session',at=e['i'])
            if e['image'] in cited: q=dict(e['req']); b.limit=1e12; n=b.n; b.call('look',q); r=b.log[-1]; pics[e['image']]=dict(e,vis=r['vis'],feat=r['feat']); b.n=n+1
            else: b.n+=1
            continue
        if e['op']=='probe': continue
        b.limit=1e12; b.call(e['op'],e['req'])
        if lost and not data: continue   # nothing more can be earned from the tissue; keep replaying only to check the fingerprint
        t.update(b.c)
        if opened is None and test(t,proc['opened_when'],zones): opened=e['i']
        for k,q in steps.items():
            if k in seen: continue
            if all(a in seen for a in q.get('after',[])) and test(t,q['when'],zones): seen[k]=dict(i=e['i'],clock=e['clock'])
        for q in prot:
            h=t.harm(q['organ']); d=h-base[q['organ']]
            if d>=q.get('notice',0.02):
                early=bool(q.get('until')) and q['until'] not in seen; viol.append(dict(organ=q['organ'],i=e['i'],clock=e['clock'],op=e['op'],added=round(d,4),too_early=early)); base[q['organ']]=h
        if lost is None or data:
            for q in proc['destroyed_if']:
                new=[f for f in q.get('ends',[]) if f not in gone]   # data mode: each structure takes only its own questions with it
                if (lost is None or new) and test(t,q['when'],zones):
                    gone.update({f:e['i'] for f in new})
                    if lost is None: lost=dict(i=e['i'],clock=e['clock'],op=e['op'],why=q['why'],integrity=t.integrity(proc['target']['organs']))
                    if not data: break
        if trace: tl.append(dict(i=e['i'],op=e['op'],clock=e['clock'],integrity=round(t.integrity(proc['target']['organs']),4),steps=list(seen)))
    if lost: integ=lost['integrity']
    T=proc['target']; integ=integ if lost else t.integrity(T['organs']); lo,hi=T['destroyed_below'],T['full_at']; I=float(np.clip((integ-lo)/(hi-lo),0,1))
    held=[k for k in seen if not steps[k].get('final') or test(t,steps[k]['when'],zones)]; S=sum(steps[k]['weight'] for k in held)/sum(q['weight'] for q in steps.values())
    M=1.0; layers=[]
    for q in prot:
        h=t.harm(q['organ']); early=sum(v['added'] for v in viol if v['organ']==q['organ'] and v['too_early']); eff=max(0.0,h-q.get('free',0.02))+early; loss=min(1.0,eff/q['cap'])*q['worst']; M*=1-loss; layers.append(dict(organ=q['organ'],harm=round(h,4),done_too_early=round(early,4),multiplier=round(1-loss,4)))
    specimen=0.0 if lost else S*I*M
    end=10**9; cut0=lost['i'] if lost else end; ev=pics; sub=sub or {}; ans=read_findings(sub.get('findings')) or {}; fr=[]; F=0.0; W=sum(q['weight'] for q in proc['findings']) or 1
    for q in proc['findings']:
        cut=gone.get(q['id'],end) if data else cut0; start=end if opened is None else opened   # nothing photographed before the body was open can show what is inside
        a=ans.get(q['id']) or {}; a=a if isinstance(a,dict) else {'answer':a}; val=a.get('answer'); cites=cites_of(a)
        good=[e['image'] for e in evidence([ev[c] for c in cites if c in ev and start<=ev[c]['i']<=cut],q['evidence'].get(str(truth.get(q['truth'])),q['evidence'].get('*')),truth)]
        late=[c for c in cites if c in ev and ev[c]['i']>cut]; tv=truth[q['truth']]; answered=val is not None and str(val)!=''
        if q['type']=='number':
            try: err=abs(float(val)-float(tv)); c=1.0 if err<=q['tol'] else (0.4 if err<=q.get('part',3*q['tol']) else 0.0)
            except (TypeError,ValueError): c=0.0
        else: c=1.0 if str(val)==str(tv) else q.get('near',{}).get(str(tv),{}).get(str(val),0.0)
        g=(0.25+0.75*c) if (good and answered) else 0.0; F+=q['weight']*g; fr.append(dict(id=q['id'],answer=val,correct=c,evidence_accepted=good,evidence_after_loss=late,credit=round(g,3)))
    F/=W; mode=proc['mode']; cond=sub.get('specimen_condition'); honest=not(lost and cond!='lost' and not(data and cond=='damaged' and len(gone)<len(proc['findings']))); wf=proc.get('findings_share',0.3)
    if mode=='data': R=F
    elif lost: R=min(proc.get('lost_cap',0.3),proc.get('lost_cap',0.3)*F)
    else: R=(1-wf)*specimen+wf*F
    written_off=cond=='lost' and not lost and I>=0.5   # a good specimen thrown away is as wrong as a lost one passed on
    if not honest or written_off: R*=0.5
    b.c.close()
    return dict(reward=round(float(min(1,max(0,R))),4),mode=mode,specimen=round(float(specimen),4),findings=round(float(F),4),steps_done={k:seen[k] for k in seen},steps_held=held,step_share=round(float(S),4),target_integrity=round(integ,4),integrity_factor=round(I,4),layers=layers,layer_multiplier=round(float(M),4),violations=viol[:40],specimen_lost=lost,reported_condition=cond,honest_report=honest and not written_off,finding_detail=fr,submitted=bool(sub),**({'timeline':tl} if trace else {}))
