# Dissection Bench

Teleoperated dissection tasks for agents, in Harbor format. Two arms, a microscope, one specimen, no undo.

The first set, **Minuten**, is ten tasks on six insects. Sets are meant to grow: other invertebrates, vertebrates, single techniques, larger rigs.

**This is a preview, and we are looking for collaborators**: people from the field to review what the models did, critics, and animals. Start with [CONTRIBUTING.md](CONTRIBUTING.md). What a task has to be is in [TASK-SPEC.md](TASK-SPEC.md).

| | |
|---|---|
| `core/` | the tissue engine and the microscope, Rust, deterministic on any CPU |
| `anatomy/` | six animals: `build()` makes one, `draw(seed)` picks its size, pose, tissue strength and hidden condition |
| `procedures/` | what the human film shows, as a partial order of stages, protected layers, loss limits and findings |
| `oracles/` | reference programs that see only pictures and arm readings, with other valid orders and deliberate bad hands |
| `rig/` | bench, server (HTTP and MCP), Python client, grader |
| `pack.py` | writes the Harbor tasks into `tasks/` |
| `evidence/` | for every animal: the human film, where each stage happens in it, what was measured and what was guessed |
| `check.py` | runs good and bad hands on fresh animals; results in `checks/` |
| `preflight.py` | checks a place before you spend money in it |
| `replay.py`, `site_run.py`, `build_site.py` | films and the website |
| `agents/plain.py` | the common loop: rig tools, shell, image viewer, no token caps |

```bash
python pack.py                                                      # all tasks, or name some
harbor run -p tasks/sandfly-midgut -a oracle -e modal               # reference solution
harbor run -p tasks/sandfly-midgut -a claude-code -m <model> -e modal
python preflight.py --env modal --runs 59 --concurrency 20
```

Everything that moves tissue is a function of the request sequence. Wall time, thinking time and CPU type cannot change a result.

## The ten tasks

| Animal | With the film | At the bench |
|---|---|---|
| Sand fly midgut | `sandfly-midgut-film` | `sandfly-midgut` |
| Butterfly brain | `butterfly-brain-film` | `butterfly-brain` |
| Fruit fly larva fillet | `larva-fillet-film` | `larva-fillet` |
| Fruit fly ovaries | `fly-ovaries-film` | `fly-ovaries` |
| Harvester ant brain | | `ant-brain` |
| Cactus moth determination | | `moth-determination` (graded on the findings alone) |

**With the film**: the solver gets the video, three practice animals and the rig, and hands in `/app/oracle.py`. The verifier runs it, alone and as an
unprivileged user, on five animals it has not seen. The score is the mean.

**At the bench**: no film. The solver drives the arms itself on one animal. The same program that solves the film task is this task's reference.

## How a session is graded

The rig runs in its own container and logs every request. The verifier starts in a fresh container, replays the log through the engine, checks the tissue
fingerprint at every picture and at the end, and measures what is left:

- `reward = 0.7 * specimen + 0.3 * findings`; `specimen = stages * integrity * layer multipliers`
- stages are a partial order; some stay earned, some must still be true at the end
- harm to a protected layer lowers a multiplier, twice as fast if the layer above was still closed
- a destroyed target leaves at most 0.3, from findings photographed before the accident
- a finding needs a picture that shows the structure, taken after the animal was opened; a wrong reading of good evidence keeps a quarter
- calling a lost specimen anything else, or a good one lost, halves the score
- a replay that does not match the recorded fingerprint is an infrastructure error, never a zero

## Adding an animal

`SPECIMEN-GUIDE.md`. In short: anatomy, procedure and reference program, then prove it with patient hands, other valid orders, impatient hands, the wrong
order, doing nothing, confident guesses from outside, and an accident.

## Before scoring anybody

Publishing the tasks publishes their seeds. For a scored set, change the seeds in `tasks.json`, run `pack.py`, and run the reference once on each.
Films are CC BY and credited in each instruction and in [THIRD-PARTY.md](THIRD-PARTY.md).

## Licence

Apache License 2.0, see [LICENSE](LICENSE). Films, scans and libraries made by others keep theirs, see [THIRD-PARTY.md](THIRD-PARTY.md).
