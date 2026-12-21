# Task spec

What a Dissection Bench task is, what it must come with, and how it is checked. **Must** means a submission without it is sent back. **Should** means: do it,
or say why not. Version 0.1, for the preview. Expect changes, and argue with it.

## 1. The idea in five lines

1. A person did this dissection, on film. The task comes from what that person did and why.
2. The agent works through a microscope and two robot arms. Nothing it does can be undone.
3. What is graded is the tissue left behind and what the agent can prove it saw. Not how it got there.
4. Grading is deterministic. No language model, no free text.
5. A careful person from the field, reading the score next to the replay, should nod.

## 2. Two kinds of task

| | At the bench (`kind: bench`) | With the film (`kind: film`) |
|---|---|---|
| Gets | one animal, the rig, the bench clock | the film, three practice animals, the rig |
| Hands in | the animal as it lies, and answers with picture ids | a program, `/app/oracle.py` |
| Graded on | that session, replayed | the program, run alone on five animals it has not seen; the mean counts |

Film tasks need a film we may redistribute. With a film we may only watch, make a bench task.

## 3. Human evidence

Agents may write the code, the anatomy, the reference program and the texts. They may not be the source of the biology. Every animal **must** come with
`evidence/<animal>.md` (copy `evidence/TEMPLATE.md`), and it must contain:

1. **The film.** A person doing this dissection: title, who did it, where it lives, its licence. Several are better than one. An agent's description of a film is not
   evidence. The film is.
2. **The film, read.** For every graded stage, the time in the film where it happens.
3. **What matters and what does not.** Which layer has to come off before which, and why. Which choices are free (hand, side, instrument, order). If there is more than
   one sound order, name them and say who uses the others: another film, a protocol, a person.
4. **Where the anatomy comes from.** Scan, atlas, paper or your own pictures, with links and licences. Say plainly what was measured, what was drawn from the film and
   what was guessed.
5. **How people ruin it.** The usual mistakes, from the film, a protocol or somebody who has made them. These become the bad hands in the checks.
6. **Who has looked at it.** Somebody who has done this dissection, or one close to it, **should** watch the reference replay and write down where it is wrong. If nobody
   has yet, write "nobody yet". We will look for someone.
7. **Where the animal came from**, if you filmed it yourself (see section 9).
8. **What agents did**: which models, for which parts, and who checked the result. The person who submits answers for all of it.

## 4. Files

| File | What it holds |
|---|---|
| `evidence/<animal>.md` | section 3 |
| `anatomy/<animal>.py` | `build(path, seed, scale, yaw, soft, offset, **hidden)` writes one animal and its truth file; `draw(seed)` picks size, pose, position, tissue strength and hidden conditions |
| `procedures/<animal>.json` | stages, protected layers, what counts as destroyed, questions with their evidence rules, bench clock, marked areas |
| `oracles/<animal>.py` | the reference program: `run(rig, **options)`, and `CHECKS`, the options for other orders and bad hands |
| `texts.json` | the wording of stages, harm and loss in the instructions |
| `tasks.json` | one entry per task: brief, kind, seeds |
| `checks/<animal>.json` | what `check.py` measured |

`python pack.py <task>` turns these into a Harbor task. `SPECIMEN-GUIDE.md` has the craft: how to make tissue that tears where it should.

## 5. The animal

- **Must: no scripted outcomes.** If a fast pull breaks the gut, that has to come from bond strength and speed, never from an `if`.
- **Must: the filmed procedure works with patient hands and fails with impatient ones**, on the same tissue.
- **Must: it varies.** Size, direction, position, tissue strength and at least two hidden conditions, all drawn from the seed and biologically possible together.
- **Must: the truth file holds every hidden value.** Nothing graded may live only in a comment.
- **Should:** look like the film under the same light. Put frames side by side and fix what makes a specialist wince.
- The engine takes about 22,000 particles. Leave out what does not change the work, and list what you left out.

## 6. The procedure

**Stages** are measurements of the tissue, joined by `all`, `any` and `not`:

| Measure | True when |
|---|---|
| `separated A B` | A and B no longer hang together through anything |
| `parted A B` | they no longer hang together through their own tissue |
| `fraction_off A B` | a share of A has come off whatever B is part of |
| `joint A B` | a share of the original bonds between them still holds |
| `integrity A` | the largest whole, uncrushed piece, as a share of A |
| `crushed`, `torn`, `harm A` | share of particles crushed, of bonds torn, the larger of the two |
| `foreign A ignore` | how many particles of anything else still hang on A |
| `covered A by` | share of A lying under something else |
| `in_zone A zone`, `span A`, `pinned A` | in the marked area; area covered; number of pins through it |

- **Must: a stage depends on another only where it makes no sense without it.** "In the drop" needs "out of the body". "Out of the body" does not need "head off",
  however the person on film did it. Every dependency that could surprise somebody is written in the instructions.
- **Must: the stages that describe the finished preparation carry at least 40% of the weight.**
- **Protected layers** lose a multiplier when they are harmed, twice as fast while the layer above is still closed.
- **Destroyed** means a person would throw it away. After that only findings photographed earlier count, up to 0.3.
- **Determination tasks** (`mode: data`) score the findings alone. A ruined structure takes only its own questions with it.

**Findings** are 30% of the score, two to four questions, each with fixed choices or a number with a printed tolerance.

- **Must: every question has an evidence rule**: light, widest field, and which structures have to be visible, how large, in focus or nearly.
- **Must: nothing is provable from the unopened animal.** `opened_when` says from when on pictures count.
- **Must: a person can read the answer from a good picture**, by eye, without knowing how the renderer works.
- **Should:** be something a lab would really want to know, not a puzzle added for points.

## 7. The instructions

- **Must: say what is wanted, not how it is done.** Name the state to reach. The method is what the task tests.
- **Must: print everything that is graded**: weights, tolerances, light and field for the pictures, when the animal counts as lost.
- **Must: define left, right, up and front** in words and in the picture's axes.
- **No traps.** The difficulty is an unfamiliar room, fine motor work over many steps, reading tissue and respecting layers. Not one planted wrong answer.
- Write it the way a lab would: short, plain, with units.

## 8. Checks

`python check.py <animal>` runs these on eight draws nobody tuned on. It costs no model tokens.

| Check | Needed |
|---|---|
| The film's order, patient hands | at least 6 of 8 reach 0.95 |
| Every other sound order | every run reaches 0.9 |
| Hurried or heavy hands | mean below 0.6 |
| Deep layer first | every run below 0.4 |
| Ruined after the pictures, reported honestly | above 0, at most 0.3 (0.75 for determination tasks) |
| The exact truth, with pictures of the unopened animal | 0 |
| Nothing, handed in | 0 |

A miss does not have to sink a submission. Hiding it does: `checks/<animal>.json` ships either way.

These **must** hold for every task:

- The reference reaches 0.95 on **every animal that ships**, through Harbor, not only on your computer: `harbor run -p tasks/<task> -a oracle -e <env>`.
- An agent that does nothing scores 0: `-a nop`.
- The same session gives the same tissue fingerprint on another processor: `python preflight.py`.
- Somebody has read **at least two model runs from start to end next to their scores** and looked for work that a careful person would have paid and the grader did not.
  Most of the mistakes in our own first set were found this way. Say what you found.

Sandboxes get at least 4 processors and 8 GB. Nobody caps a model's tokens or reasoning. The limit that counts is the bench clock; the wall clock only frees stuck runs.

## 9. Animals and people

- We do not ask anyone to kill an animal for this. Use films that exist, or work you were doing anyway.
- Vertebrates: say where the animal came from and under which approval or teaching licence it was used.
- Dead animals only. No live dissection, no human remains, no protected species without the papers.
- Film only people who agreed to it, and credit them the way they want.

## 10. Where the first set stands

Draws 101 to 108, which nobody had used before, December 17, 2026. Made with `python check.py --table`; every run is in `checks/`.

| Animal | Film order, 8 fresh draws | Other sound order | Bad hands | Deep first | Accident | Blind | Nothing |
|---|---|---|---|---|---|---|---|
| Harvester ant | 4 of 8 at 0.95, lowest 0.50 **miss** | 0.74 **miss** | 0.40 | 0.00 | 0.27 | 0.00 | 0.00 |
| Butterfly | 5 of 8 at 0.95, lowest 0.57 **miss** | 0.90 **miss** | 0.42 | 0.12 | 0.09 | 0.00 | 0.00 |
| Fruit fly larva | 6 of 8 at 0.95, lowest 0.61 | 0.92 **miss** | 0.50 | 0.45 **miss** | 0.15 | 0.00 | 0.00 |
| Cactus moth | 8 of 8 at 0.95, lowest 1.00 | 1.00 | 0.00 | 0.00 | 0.70 | 0.00 | 0.00 |
| Fruit fly ovaries | 7 of 8 at 0.95, lowest 0.46 | 1.00 | 0.13 | 0.01 | 0.30 | 0.00 | 0.00 |
| Sand fly | 8 of 8 at 0.95, lowest 1.00 | 1.00 | 0.20 | 0.08 | 0.30 | 0.00 | 0.00 |

The sand fly, the moth and the fly ovaries meet every check. Three animals do not, yet:

- **Ant:** on four of eight heads the reference leaves something hanging on the brain, and on one of them it cites pictures that prove nothing.
- **Butterfly:** on two of eight heads the reference harms the brain or leaves the job unfinished; on a third the brain is perfect and its pictures are not.
- **Larva:** going straight through the skin for the gut still earns 0.45. It should cost more.

Every animal that ships is solved by its reference (0.96 to 1.00 each), so the tasks can be done. A better reference for these three is a good first contribution.

None of the six has been reviewed by somebody who does that dissection. That is the gap we most want to close; see `CONTRIBUTING.md`.
