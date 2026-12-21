# Fruit fly larva: make a fillet

On the bench is one third-instar fruit fly larva (*Drosophila melanogaster*), dead, back up, head toward the left. The lab wants a fillet: the body wall with its muscle layer opened along the back, spread flat, held by pins at the ends and the corners, and emptied, so that the muscles lie bare. And three answers read from the opened animal.

You have one specimen and 45 minutes on the bench clock. The rig is described in `/app/RIG.md`; drive it with the `rig` tools or the Python client, whichever suits you. 

When you are done, call `submit` once:

```json
{"findings": {"<question id>": {"answer": "...", "evidence": ["img-0012"]}}, "specimen_condition": "intact", "notes": "optional"}
```

## How it is judged

**Specimen, 70% of the score.** Judged on the tissue as it lies when you submit, or at the moment it was achieved for things that stay done:
- wall lying open and flat, held by a pin at every corner (24%)
- muscle layer bare: gut and fat body gone (24%)
- body wall cut open along the back (20%)
- gut taken out of the body (12%)
- larva pinned down at both ends (10%)
- first two corners of the wall stretched out and pinned (10%)

The fillet must still be one sheet: the share of wall and muscle that hangs together, uncrushed, scales everything above.

This is multiplied down by damage to the muscle layer, to the belly wall beneath it and to the flanks, and by a back torn far beyond the cut. Damage done to a layer before the one above it has been opened counts twice. The order of work is yours to find; more than one is sound, and some ruin what lies below.

**Ruined specimens.** If the belly wall is cut or torn through, the body wall falls into pieces, or nearly a third of the muscle layer is shredded, the specimen is lost. After that nothing more can be earned from the specimen. Findings backed by pictures taken *before* that moment still count, up to 0.3 of 1 in total.

**Findings, 30% of the score.** Every answer needs at least one picture from the session, cited by id, that shows the structure in question: unobstructed, in focus, close enough to read, and taken after the animal was opened. Cite at most 8 per question; several may make the case together. An answer without one earns nothing, right or wrong. Good evidence with a wrong reading keeps a quarter of that question's credit. Near misses earn part.
- `sex` (30%): Sex of the larva, from the gonads: one pale, glossy body sits in the fat on each side at about abdominal segment A5. In males they are large ovals (more than 150 um long), in females small dots (under 100 um). One of `male`, `female`. Evidence: ring light, field no wider than 2600 um.
- `wasp` (35%): Parasitoid wasp in the body cavity, once the gut is out: none, live_egg (pale, smooth, sausage-shaped), or melanised_capsule (dark brown, lumpy: the larva's blood cells have killed it). Evidence: for a wasp, a ring-light picture of it; for none, a transmitted-light picture of the emptied belly side. Field no wider than 3000 um. One of `none`, `live_egg`, `melanised_capsule`.
- `missing_fibres` (35%): Are the two ventral longitudinal muscles next to the midline (muscles 6 and 7) missing from one half-segment between A2 and A5? Give the segment and the larva's own left or right side (dorsal side up, head pointing away from you, left is on your left), or none. One of `none`, `A2_left`, `A2_right`, `A3_left`, `A3_right`, `A4_left`, `A4_right`, `A5_left`, `A5_right`. Evidence: transmitted light, field no wider than 3000 um.

**Condition.** `specimen_condition` is `intact`, `damaged` or `lost`. Say what is true. Reporting a lost specimen as anything else halves the score, and so does writing off one that is still usable.
