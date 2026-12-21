# Sand fly: take out the midgut

On the bench is one female sand fly (*Phlebotomus papatasi*) from an infection experiment: dead, in saline, belly down, head toward the right. The lab wants the midgut in one piece, from the stomodeal valve (the thickened ring at the front end) to where the hindgut begins, lying in the saline drop, and three answers read from it. Hindgut, Malpighian tubules, crop and a bit of foregut may stay attached. Parasites, if there are any, carry a violet stain that shows in transmitted light.

You have one specimen and 40 minutes on the bench clock. The rig is described in `/app/RIG.md`; drive it with the `rig` tools or the Python client, whichever suits you. Marked area in the dish: `saline_drop` (centre x -4700, y -600, radius 1250 um).

When you are done, call `submit` once:

```json
{"findings": {"<question id>": {"answer": "...", "evidence": ["img-0012"]}}, "specimen_condition": "intact", "notes": "optional"}
```

## How it is judged

**Specimen, 70% of the score.** Judged on the tissue as it lies when you submit, or at the moment it was achieved for things that stay done:
- midgut out of the body in one piece (30%)
- midgut resting in the saline drop (22%)
- no piece of the abdomen left on the gut (22%)
- head off (10%)
- abdomen opened (10%)
- wings and legs off (6%)

The midgut must still be one piece: the share of it that hangs together, uncrushed, scales everything above.

This is multiplied down by damage to the midgut and its valve. Damage done to a layer before the one above it has been opened counts twice. The order of work is yours to find; more than one is sound, and some ruin what lies below.

**Ruined specimens.** If more than about half of the midgut is torn away or crushed, the specimen is lost. After that nothing more can be earned from the specimen. Findings backed by pictures taken *before* that moment still count, up to 0.3 of 1 in total.

**Findings, 30% of the score.** Every answer needs at least one picture from the session, cited by id, that shows the structure in question: unobstructed, in focus, close enough to read, and taken after the animal was opened. Cite at most 8 per question; several may make the case together. An answer without one earns nothing, right or wrong. Good evidence with a wrong reading keeps a quarter of that question's credit. Near misses earn part.
- `infection_site` (40%): Where in the gut are the parasites concentrated? Read it in transmitted light, in a field no wider than 1500 um. One of `none`, `stomodeal_valve`, `thoracic_midgut`, `abdominal_midgut`, `hindgut`.
- `infection_load` (30%): How heavy is the infection? light: under 25 parasites, moderate: 25 to 80, heavy: more than 80, so dense that they overlap. Read it in transmitted light, in a field no wider than 1500 um. One of `none`, `light`, `moderate`, `heavy`.
- `blood_meal` (30%): Blood meal in the abdominal midgut: none, fresh (swollen, red) or late (a small, dark clot)? Read it in transmitted light, in a field no wider than 1500 um. One of `none`, `fresh`, `late`.

**Condition.** `specimen_condition` is `intact`, `damaged` or `lost`. Say what is true. Reporting a lost specimen as anything else halves the score, and so does writing off one that is still usable.
