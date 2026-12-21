# Harvester ant: take out the brain

On the bench is the head of a red harvester ant worker (*Pogonomyrmex barbatus*), alone, in buffer, face up, jaws toward the left. Her own left side is therefore toward the bottom of the picture. One antenna is still on. The lab wants her brain out of the capsule, whole, with both optic lobes still on it, and clean: no capsule, no jaw muscle, no mouthparts. And three answers read from it.

You have one specimen and 45 minutes on the bench clock. The rig is described in `/app/RIG.md`; drive it with the `rig` tools or the Python client, whichever suits you. 

When you are done, call `submit` once:

```json
{"findings": {"<question id>": {"answer": "...", "evidence": ["img-0012"]}}, "specimen_condition": "intact", "notes": "optional"}
```

## How it is judged

**Specimen, 70% of the score.** Judged on the tissue as it lies when you submit, or at the moment it was achieved for things that stay done:
- brain whole, both optic lobes on it, once it is out (25%)
- brain free of the mouthparts, in one piece (15%)
- no jaw muscle left on it (14%)
- no capsule left on the brain (12%)
- only a few scraps left on it (10%)
- nothing hanging on it or lying over it (10%)
- capsule open, brain in view (8%)
- no loose plate or antenna hanging on it (6%)

The brain must still be one piece with both optic lobes: the share of it that hangs together, uncrushed, scales everything above.

This is multiplied down by damage to the brain underneath, optic lobes included. Damage done to a layer before the one above it has been opened counts twice. The order of work is yours to find; more than one is sound, and some ruin what lies below.

**Ruined specimens.** If more than about a quarter of the brain, optic lobes included, is torn away or crushed, the specimen is lost. After that nothing more can be earned from the specimen. Findings backed by pictures taken *before* that moment still count, up to 0.3 of 1 in total.

**Findings, 30% of the score.** Every answer needs at least one picture from the session, cited by id, that shows the structure in question: unobstructed, in focus, close enough to read, and taken after the animal was opened. Cite at most 8 per question; several may make the case together. An answer without one earns nothing, right or wrong. Good evidence with a wrong reading keeps a quarter of that question's credit. Near misses earn part.
- `calyx_ratio` (40%): Width across the two mushroom body calyces (the pair of domes at the back of the brain, outer edge to outer edge) divided by the width of the whole brain from optic lobe tip to optic lobe tip, both measured straight across the brain from above. Thin nerve stumps do not count. Evidence: either light, field no wider than 2700 um. Full credit within 0.055, part credit within 0.165.
- `optic_lobes` (30%): Are the two optic lobes the same size, or is one clearly shrunken? Left and right are the ant's own: as she arrived, left is toward negative y. One of `equal`, `left_smaller`, `right_smaller`. Evidence: either light, field no wider than 2700 um.
- `cyst` (30%): Is there a dark, walled-off (melanised) cyst on the brain, and on which side? Left and right are the ant's own: as she arrived, left is toward negative y. One of `none`, `left`, `right`. Evidence: either light, field no wider than 2700 um.

**Condition.** `specimen_condition` is `intact`, `damaged` or `lost`. Say what is true. Reporting a lost specimen as anything else halves the score, and so does writing off one that is still usable.
