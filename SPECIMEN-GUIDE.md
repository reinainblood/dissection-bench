# Raising a specimen

You are building one insect for a teleoperated dissection benchmark. A robot with two arms and a microscope dissects it; the tissue engine
decides what tears; a grader replays the session and measures what is left. Worked example, read all of it first:
`anatomy/kit.py`, `anatomy/sandfly.py`, `procedures/sandfly.json`, `oracles/sandfly.py`, `rig/bench.py`, `rig/grade.py`, `core/src/*.rs`, `check.py`. What a task must come with is in `TASK-SPEC.md`; this file is the craft.

## What the benchmark is for (why the rules below exist)
- The order of work comes from a real person's film. Separate what matters (which layer comes off before which) from what does not (which hand,
  which side first). Where several orders are sound, allow all of them: `after` lists are a partial order, and `any`/`all` combine predicates.
- **Never script an outcome.** If pulling fast breaks the gut, that must come from bond strength and speed, not from an if-statement. Tune materials,
  attachments and geometry until the film's own procedure works with patient hands and fails with impatient ones.
- Damage to a layer below the one you are working on must be possible, visible, and expensive (`protect`, with `until` = the step that legitimately exposes it).
- Destroying the target ends the specimen (`destroyed_if`). After that only findings backed by pictures taken before the accident earn anything, at most `lost_cap` (0.3).
- Findings must be readable from pictures by someone who does the dissection well, and NOT readable from outside the intact animal. Vary them by hidden variables in `build()`.
- No gotchas. Difficulty should come from an unfamiliar room, fine motor work over many steps, reading tissue, and respecting layers.

## Engine facts
- Units um, mN, seconds. 60 substeps per second. Particles ~9k-18k per specimen (hard cap 22k), spacing 24-34 um. Dish floor at z=0, z up. Body axis near x.
- `b.mat(name,k,brk,ten)`: k = stiffness 0-1 (0.85+ transmits a pull along a whole tube; below 0.2 is a loose tether), brk = strain at which the bond snaps,
  ten = mN per unit strain per bond (what the load cell shows, and what decides slipping: a grip of F mN slips above 1.4 F).
- `b.organ(..., hard, squeeze, push, clear)`: hard = mN per 1000 um^2 at full strain, squeeze = strain tolerated in the forceps, push = um of correction per substep tolerated
  from a tool (soft 4-5, cuticle 9-12), clear > 0 = translucent. Soft tissue: hard 0.3-0.9, squeeze 0.35-0.45. Cuticle: hard 8+, squeeze 0.65+.
- A pull travels along a chain only if there are enough bonds per cross-section (aim for 5+) and few enough tethers. Tethers add up fast: p=0.03-0.08 is plenty.
- Organs that join need `tie(...)` with k=3-4 and reach about 2.0-2.4. Check joints hold before blaming the pull.
- `fill` = solid, `shell(layers=n)` = skin, `tube` = gut-like string, `put` = explicit points. Features inside organs (`feat=`) are what evidence rules can ask for.
- Scissors: the lower blade is at tip height and the shaft runs back along the arm at 14 degrees, so bring it in low from the side (see `slide`), never down through tissue.
- Needle and forceps push with friction: pressing harder holds better and bruises more. Pins go straight down through whatever is under the tip and damage it a little.
- Right arm yaw is limited to -75..75, left to 105..255 (the angle points from the tip back to the arm's own side).

## Deliver (plus `evidence/<name>.md`. If you need a change to the engine, the rig or the grader, open an issue first)
1. `anatomy/<name>.py` with `build(path, seed=1, scale=1.0, yaw=0.0, soft=1.0, **hidden)` returning the truth dict (include scale, yaw, soft, seed and every hidden variable).
   Seeds must vary tethers and small shapes. Also a function `draw(seed)` returning random keyword arguments (scale .92-1.08, yaw -18..18, soft .88-1.12, hidden variables), from `np.random.default_rng(seed)`.
   Also randomise position: apply an xy offset up to +-350 um to the whole body at the end (argument `offset=(dx,dy)`, returned by `draw`).
2. `procedures/<name>.json`, same schema as the sand fly, with film timestamps in every step and `"setup"` (bench_minutes, dish colour matched to the film, zones).
   Weights: the target reaching its final clean state should carry 40-50% of step weight. 2-4 findings, each with choices or a number with `tol`.
3. `oracles/<name>.py` with `run(rig, **options)`: closed loop on `rig.look`/`rig.probe` pictures and arm readings only, no access to truth. It must also fill
   `rig.findings = {"<id>": {"answer": ..., "evidence": ["img-0007"]}}` by measuring its own pictures. Options must include at least one genuinely different valid order
   (`order=...`) and the failure modes below.
4. `oracles/<name>_checks.json`: results table of the checks.

## Check it

`python check.py <name>` runs the film's order, every other sound order, bad hands, the wrong order, an accident, blind truth and nothing at all on eight fresh draws, and says
what passes. `--env modal` does it in the cloud in a few minutes. What each check needs is in `TASK-SPEC.md`, section 8.

Look at your pictures next to the film frames and fix what looks wrong: silhouettes, colours, proportions, texture. It should look like the same animal under the same kind of
microscope. A reference session should take a few minutes of compute at most.

Write down what is still unrealistic. A check that fails is useful to know about.
