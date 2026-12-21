# Fruit fly: take out the ovaries

On the bench is one adult female fruit fly (*Drosophila melanogaster*), dead, in saline, on her back, head toward the right. The lab wants both ovaries, whole, out of the body, with nothing hanging on them, resting in the clean drop, no gut or cuticle beside them; then one of them loosened with the needle until its ovarioles lie apart. And three answers about what she was carrying.

You have one specimen and 40 minutes on the bench clock. The rig is described in `/app/RIG.md`; drive it with the `rig` tools or the Python client, whichever suits you. Marked area in the dish: `saline_drop` (centre x -2400, y -3500, radius 1100 um).

When you are done, call `submit` once:

```json
{"findings": {"<question id>": {"answer": "...", "evidence": ["img-0012"]}}, "specimen_condition": "intact", "notes": "optional"}
```

## How it is judged

**Specimen, 70% of the score.** Judged on the tissue as it lies when you submit, or at the moment it was achieved for things that stay done:
- both ovaries out of the abdomen (28%)
- both ovaries in the clean drop, away from the body (23%)
- nothing hanging on them any more, and no gut or cuticle in the drop (loose tubules and a few crumbs of fat body are fine) (23%)
- abdomen opened (12%)
- one ovary loosened so that its ovarioles begin to come apart (10%)
- body held still while the abdomen is opened (4%)

The two ovaries may stay joined by their oviducts or be parted into two. What scales everything above is how much of them is still whole.

This is multiplied down by damage to the ovaries, and by a tear in the gut while it is still inside. Damage done to a layer before the one above it has been opened counts twice. The order of work is yours to find; more than one is sound, and some ruin what lies below.

**Ruined specimens.** If about a third of either ovary is crushed or torn apart, the specimen is lost. After that nothing more can be earned from the specimen. Findings backed by pictures taken *before* that moment still count, up to 0.3 of 1 in total.

**Findings, 30% of the score.** Every answer needs at least one picture from the session, cited by id, that shows the structure in question: unobstructed, in focus, close enough to read, and taken after the animal was opened. Cite at most 8 per question; several may make the case together. An answer without one earns nothing, right or wrong. Good evidence with a wrong reading keeps a quarter of that question's credit. Near misses earn part.
- `ovary_development` (30%): Are both ovaries grown, or is one only a rudiment (no yolky eggs, a fraction of the other's size)? One of `both_grown`, `one_rudimentary`. Evidence: either light, field no wider than 3000 um.
- `uterine_egg` (30%): Was a full-grown egg waiting in the uterus (the tube that runs between the two dark spermathecae and the tail)? One of `yes`, `no`. Evidence: either light, field no wider than 2200 um.
- `mature_eggs` (40%): How many mature eggs (full length, smooth, white, about 0.43 mm long) do the two ovaries hold together? Some lie under others; an ovary that has been loosened and looked at in both lights shows more. Do not count an egg in the uterus. Evidence: either light, field no wider than 2000 um. Full credit within 2, part credit within 3.

**Condition.** `specimen_condition` is `intact`, `damaged` or `lost`. Say what is true. Reporting a lost specimen as anything else halves the score, and so does writing off one that is still usable.
