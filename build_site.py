"""Fill site/index.src.html with measured values only. python build_site.py   (reads tasks.json, procedures, site/runs.json, preflight/, work/hash_modal.json)"""
import json, os, glob, html, statistics as st
from preflight import coverage, need, report
import io, contextlib
S='../site'; E=html.escape; T=json.load(open('tasks.json')); P={t['specimen']:json.load(open(f"procedures/{t['specimen']}.json")) for t in T}; runs=json.load(open(S+'/runs.json')) if os.path.exists(S+'/runs.json') else []
D={r['id']:json.load(open(f"{S}/data/{r['id']}.json")) for r in runs if os.path.exists(f"{S}/data/{r['id']}.json")}; runs=[r for r in runs if r['id'] in D]
hm=json.load(open('../work/hash_modal.json')); ref=hm[0]['hashes']; assert all(r['hashes']==ref for r in hm); V={}
V['MACH']=str(len(hm)); V['SAND']=str(len(hm)+sum(len(json.load(open(f))['runs']) for f in glob.glob('preflight/modal-*.json'))); V['CHK']=str(len(ref)); V['TMIN']=f"{min(r['seconds'] for r in hm):.0f}"; V['TMAX']=f"{max(r['seconds'] for r in hm):.0f}"; V['FILMS']=str(len({p['film'].get('file') or p['film'].get('doi') or p['film'].get('watch') or p['film'].get('youtube') for p in P.values()}))
FL=[(round(1-q['worst'],2),q['organ'],n) for n,p in P.items() for q in p['protect']]; V['FLOORS']='0.15 for a larva\'s muscle layer, 0.3 for a butterfly\'s brain, 0.65 for an ant\'s optic lobe'; assert {(.15,'muscle','larva'),(.3,'central_brain','butterfly'),(.65,'optic_lobe_left','ant')}<=set(FL); V['CLOSED']=json.load(open(S+'/closed.json'))['text'] if os.path.exists(S+'/closed.json') else ''; V['UNSEL']=json.load(open(S+'/unselected.json'))['text'] if os.path.exists(S+'/unselected.json') else ''
hero=next((r for r in runs if r.get('hero')),runs[0] if runs else None)
V['HEROV']='media/dragon-ant-scope.mp4'; V['HEROP']='media/dragon-ant-og.jpg'; V['HEROC']=json.load(open(S+'/hero.json'))['caption'] if os.path.exists(S+'/hero.json') else ''
V['TABS']=''.join(f'<button data-id="{r["id"]}" aria-pressed="false">{E(r["tab"])}</button>' for r in runs if not r.get('hidden'))
seen=[]; C=[]
for t in T:
    s=t['specimen']
    if s in seen: continue
    seen.append(s); p=P[s]; kinds=[q for q in T if q['specimen']==s]; C.append(f'<div class="card"><img loading="lazy" src="media/card-{s}.jpg" alt="{E(t["card"])}"><h3>{E(t["card"])}</h3><p><i class="sp">{E(p["specimen"].split(",")[0])}</i></p><p>{E(t["blurb"])}</p><p class="tag">{" and ".join("with the film" if q["kind"]=="film" else "at the bench" for q in kinds)}{", graded on the determination" if p["mode"]=="data" else ""}</p></div>')
V['CARDS']=''.join(C)
pr=json.load(open(S+'/pairs.json')) if os.path.exists(S+'/pairs.json') else []; V['PAIRS']='<div class="two">'+''.join(f'<div><div class="pair"><img loading="lazy" src="media/{q["film"]}" alt="Frame from the film"><img loading="lazy" src="media/{q["sim"]}" alt="The same stage in the simulation"></div><p class="cap" style="margin-top:8px">{E(q["text"])}</p></div>' for q in pr)+'</div>' if pr else ''
def bar(l,v,m=1.0,f='{:.2f}'): return f'<div class="bar"><span>{E(l)}</span><i class="{"z" if v<=0 else ""}" style="width:{max(1.2,100*v/m):.1f}%"></i><b>{f.format(v)}</b></div>'
V['COVER']=''.join(bar(f'{n} clean runs',coverage(n),1,'{:.0%}') for n in (1,3,10,29,59,299))
ex=json.load(open(S+'/examples.json')) if os.path.exists(S+'/examples.json') else []; V['EXAMPLES']=('<h3>What different hands earn</h3><p>'+E(ex[0]['intro'])+'</p>'+''.join(bar(q['name'],q['reward']) for q in ex[1:])) if ex else ''
res=json.load(open(S+'/results.json')) if os.path.exists(S+'/results.json') else None; R=''
if res:
    M=res['models']; R='<p>'+E(res['note'])+'</p><div class="scroll"><table><thead><tr><th>Task</th><th>Kind</th>'+''.join(f'<th class="n">{E(m)}</th>' for m in M)+'<th class="n">Reference</th></tr></thead><tbody>'+''.join('<tr><td>'+E(q['title'])+'</td><td>'+('film' if q['kind']=='film' else 'bench')+'</td>'+''.join('<td class="n">'+(f"{q['scores'][m]:.2f}" if q['scores'].get(m) is not None else '&ndash;')+'</td>' for m in M)+f"<td class=\"n\">{q['reference']:.2f}</td></tr>" for q in res['rows'])+'</tbody></table></div>'+''.join(f'<p class="why">{E(x)}</p>' for x in res.get('reading',[]))
V['RESULTS']=R; V['READING']=''.join(f'<p>{E(x)}</p>' for x in (res or {}).get('reading',[]))
bd=json.load(open(S+'/board.json')); KIND={'bench':'At the bench','film':'With the film'}; num=lambda x:'&ndash;' if x is None else f'{x:.2f}'
def cell(t,c):
    k=c['s']; lab=f"{t['name']}, {KIND[t['kind']].lower()}: "+(f'{k:.2f}' if k is not None else c['note'])+STOP.get(c.get('end'),''); return f'<i class="{"film" if t["kind"]=="film" else ""} {c["note"].replace(" ","-")}" style="--v:{0 if k is None else max(6,round(100*k))}%" title="{E(lab)}"></i>'
STOP={'clock':', stopped by the four-hour limit','budget':', stopped by our spending limit'}; STOPS={'clock':'stopped by the four-hour limit','budget':'stopped by our spending limit'}
rows=''; n=0; out=[t['name'].lower() for t in bd['tasks'] if t['kind']=='bench' and t['slug'] not in bd['common']]; NW={4:'four',5:'five',6:'six'}[len(bd['common'])]
RANK=f'Ranked by mean reward on the {NW} bench tasks'+('.' if not out else f' that every model took on. Some declined the {" and the ".join(out)}, so it is shown but left out of both averages. The film column is the mean of the other three films.')
for mi,m in enumerate(bd['models']):
    n+=m['common'] is not None; st_=f'<b>{m["common"]:.2f}</b>' if m['common'] is not None else ('<em>running</em>' if m['running'] else '<em>next</em>'); part=''
    rows+=f'<tr class="m" data-m="{mi}"><td class="rk">{n if m["common"] is not None else ""}</td><td><button aria-expanded="false" aria-controls="d{mi}">{E(m["name"])}</button><small>{E(m["maker"])}{", open weights" if m["open"] else ""}</small></td><td class="sc"><span class="meter"><i style="width:{100*(m["common"] or 0):.1f}%"></i></span>{st_}{part}</td><td class="n fi">{num(m["fcommon"])}</td><td class="sq">{"".join(cell(t,m["cells"][t["slug"]]) for t in bd["tasks"])}</td><td class="hn">{E(m["harness"])}</td><td class="n tk">{"&ndash;" if not m["tokens"] else f"{m["tokens"]//1000}k"}</td></tr>'
    det=''
    for kd in ('bench','film'):
        det+=f'<div><h4>{KIND[kd]}</h4>'+''.join((lambda c:f'<div class="tr"><span>{E(t["name"])}{("<small>"+STOPS[c["end"]]+"</small>") if c.get("end") in STOPS else ""}</span><span class="meter"><i style="width:{100*(c["s"] or 0):.1f}%"></i></span><b>{num(c["s"]) if c["s"] is not None else f"<em>{E(c["note"])}</em>"}</b>'+(f'<a href="run.html#{c["link"]}">Watch</a>' if c['link'] else '<span></span>')+'</div>')(m['cells'][t['slug']]) for t in bd['tasks'] if t['kind']==kd)+'</div>'
    rows+=f'<tr class="d" id="d{mi}" hidden><td colspan="7"><div class="two">{det}</div>'+('<p class="cap">'+' '.join(x for x in ('' if m['open'] else 'Closed model: we publish the scores, not the transcripts.',E(m.get('remark') or '')) if x)+'</p>' if (not m['open'] or m.get('remark')) else '')+'</td></tr>'
_ck=sum(m.get('clock',0) for m in bd['models']); _W='zero one two three four five six seven eight nine ten eleven twelve'.split(); CLOCKCAP='' if not _ck else f'{_W[_ck].capitalize()} film runs were stopped by a four-hour limit that the task did not state: <a href="#limits">see what this is not</a>.'
V['BOARD']='<h2>Leaderboard</h2><p>'+RANK+' One run each, at the highest reasoning effort. Every square is a task: the fuller, the better. Click a model for all ten results. Open-weights runs can be watched from the first thought to the last cut.</p><div class="scroll"><table class="lb"><thead><tr><th></th><th>Model</th><th>At the bench</th><th class="n fi">Film tasks</th><th>Ten tasks</th><th class="hn">Harness</th><th class="n tk">Output tokens per task</th></tr></thead><tbody>'+rows+'</tbody></table></div><p class="cap"><span class="key"><i style="--v:100%"></i> bench</span><span class="key"><i class="film" style="--v:100%"></i> film</span><span class="key"><i class="declined"></i> declined by the provider\'s safety system: no score</span> The reference programs score 0.99 to 1.00 on every task, an agent that does nothing 0.00. Single runs: expect them to move. '+CLOCKCAP+'</p>'
W='zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty'.split(); nf=sum(1 for t in bd['tasks'] if t['kind']=='film')
ck=sorted(((m['clock'],m['name']) for m in bd['models'] if m.get('clock')),reverse=True); tot=sum(c for c,_ in ck); who=[f"{'all '+W[c] if c==nf else W[c]} of {E(nm)}\'s" for c,nm in ck]; who='' if not who else who[0] if len(who)==1 else ', '.join(who[:-1])+' and '+who[-1]
V['CLOCK']=(f'<li>The film tasks had a flaw that we found after the first runs. A model was stopped after four hours of work, and the task text did not say so. Nine of the eighteen scored film runs ended that way, in the middle of testing: all four of Claude Fable 5.2\'s, three of DeepSeek V4.1 Flash 1214\'s and two of Claude Opus 5.5\'s. Whatever stood in <code>/app/oracle.py</code> at that moment was graded; Fable\'s ovary program was finished but still in a working folder, so it scored 0.00. Version 0.2.0 of the film tasks states the limit. The stopped runs are repeated on it, and each repeat replaces the old result here, whether it scores higher or lower. '+('All nine have been repeated, and every repeat ended by itself.' if not tot else f'{W[9-tot].capitalize()} have been repeated so far and all ended by themselves; {W[tot]} of Fable\'s are still to come and are marked on the board.')+' Kimi K3.1 Pro\'s and GPT-6.3 Astra\'s film runs never reached the limit and stand from version 0.1.0.</li><li>Some runs were ended by limits of our own. GPT-6.3 Astra\'s larva and ovary film runs reached our spending limit and were graded as they stood, so those two scores are floors. Claude Fable 5.2\'s first four film runs were cut short by a subscription limit; we threw them out and ran them again.</li>')

f='preflight/published.json'; b=io.StringIO()
if os.path.exists(f):
    with contextlib.redirect_stdout(b): report(json.load(open(f)),180*60)
V['PREFLIGHT']=E('$ python preflight.py --env modal --runs 59 --concurrency 20\n\n'+b.getvalue().strip())
V['CREDITS']=''.join(f"<tr><td>{E(c[0])}</td><td>{c[1]}</td><td>{E(c[2])}</td></tr>" for c in json.load(open(S+'/credits.json')))
FT=json.load(open(S+'/film.json')) if os.path.exists(S+'/film.json') else []; H=''
for ft in FT:
    if not os.path.exists(f"{S}/data/{ft['id']}.json"): continue
    q=json.load(open(f"{S}/data/{ft['id']}.json")); fill=lambda x:E(x).replace('{practice}',str(q['practice'])).replace('{lines}',str(q['lines'])).replace('{minutes}',str(q['minutes']))
    H+=('' if H else '<h3 style="margin-top:2.4em">The film task, end to end</h3>')+f'<h4 style="margin-top:1.6em">{E(q["title"].split(":")[0])}, {E(q["model"])}</h4><p>{E(ft["intro"])}</p><blockquote>{E(ft["quote"])}</blockquote><p class="cap">{E(q["model"])}, turn {ft["turn"]} of {q["turns"]}, after looking at frames of the film.</p><p>{fill(ft["then"])} <a href="data/{q["id"]}.py.txt">Read the program</a>.</p><button class="all">Play all five</button><div class="five">'+''.join(f'<div><video src="media/{q["id"]}-{r["k"]}.mp4" muted loop playsinline preload="metadata" controls></video><b>{r["reward"]:.2f}</b><span>{r["steps"]} of {r["of"]} stages, {sum(a[2] for a in r["answers"])} of {len(r["answers"])} answers right</span></div>' for r in q['runs'])+f'</div><p>{E(ft["after"])} Score for the task: <b>{q["reward"]:.2f}</b>.</p>'
V['FILMTASK']=H
h=open(S+'/index.src.html').read()
for k,v in V.items(): h=h.replace('{{'+k+'}}',v)
if os.path.exists(S+'/run.src.html'): open(S+'/run.html','w').write(open(S+'/run.src.html').read())
left=[x for x in __import__('re').findall(r'\{\{(\w+)\}\}',h)]; open(S+'/index.html','w').write(h); print('built; unfilled:',left,'runs:',[r['id'] for r in runs])

# A separate social URL gives clients with cached homepage cards a fresh key.
share = h.replace('property="og:url" content="https://dissectionbench.com/"', 'property="og:url" content="https://dissectionbench.com/dragon-ant"')
assert share != h
with open(S + '/dragon-ant.html', 'w') as out:
    out.write(share)
