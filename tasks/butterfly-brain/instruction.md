# Butterfly: free the brain

On the bench is the head of an adult butterfly (*Bicyclus anynana*). Antennae are still on; palps and proboscis are gone, the scales are scraped off and the tissue has been fixed overnight. The head lies face up, antennae pointing away from you. It comes from a mosaic eye-colour knockout, so the two eyes of one animal can differ. The lab wants the whole brain, central brain with both optic lobes still attached, clean and white: no cuticle, no eye pigment, no capsule, as few air tubes on it as you can manage, resting in the clean drop. And four answers read from what you uncover.

You have one specimen and 40 minutes on the bench clock. The rig is described in `/app/RIG.md`; drive it with the `rig` tools or the Python client, whichever suits you. Marked area in the dish: `clean_drop` (centre x 2500, y -2000, radius 1100 um).

When you are done, call `submit` once:

```json
{"findings": {"<question id>": {"answer": "...", "evidence": ["img-0012"]}}, "specimen_condition": "intact", "notes": "optional"}
```

## How it is judged

**Specimen, 70% of the score.** Judged on the tissue as it lies when you submit, or at the moment it was achieved for things that stay done:
- whole brain resting in the clean drop (22%)
- nothing but brain in the piece: no cuticle, pigment or capsule (14%)
- no cuticle left on the left eye (9%)
- no cuticle left on the right eye (9%)
- brain free of the head capsule, both optic lobes attached (9%)
- brain in view between the two eyes (8%)
- no eye pigment left on the left optic lobe (8%)
- no eye pigment left on the right optic lobe (8%)
- no air tubes on it either (8%)
- antennae off (5%)

The brain must still be one piece with both optic lobes: the share of it that hangs together, uncrushed, scales everything above. The eyes have to be peeled off the lobes: a brain pulled out of unpeeled eyes earns nothing for being clean or in the drop.

This is multiplied down by damage to the brain underneath, optic lobes included. Damage done to a layer before the one above it has been opened counts twice. The order of work is yours to find; more than one is sound, and some ruin what lies below.

**Ruined specimens.** If more than about half of the brain, optic lobes included, is torn away or crushed, the specimen is lost. After that nothing more can be earned from the specimen. Findings backed by pictures taken *before* that moment still count, up to 0.3 of 1 in total.

**Findings, 30% of the score.** Every answer needs at least one picture from the session, cited by id, that shows the structure in question: unobstructed, in focus, close enough to read, and taken after the animal was opened. Cite at most 8 per question; several may make the case together. An answer without one earns nothing, right or wrong. Good evidence with a wrong reading keeps a quarter of that question's credit. Near misses earn part.
- `left_eye_pigment` (15%): Screening pigment in the retina of the left eye: maroon (wild type) or orange (ommochrome-deficient)? Left means the side toward negative x when the head arrived, however it lies later. One of `maroon`, `orange`. Evidence: ring light, field no wider than 4000 um.
- `right_eye_pigment` (15%): The same for the right eye (the side toward positive x on arrival). One of `maroon`, `orange`. Evidence: ring light, field no wider than 4000 um.
- `nodule` (35%): Is there a melanised (black) nodule in the brain surface, and where? Left and right as above. One of `none`, `optic_lobe_left`, `central_brain`, `optic_lobe_right`. Evidence: ring light, field no wider than 3500 um.
- `lobe_ratio` (35%): Size of the optic lobes relative to the central brain. Take the greatest width of each optic lobe at right angles to the long axis of the brain, average the two, and divide by the width of the central brain at its middle. Two decimals. Evidence: ring light, field no wider than 3500 um. Full credit within 0.08, part credit within 0.24.

**Condition.** `specimen_condition` is `intact`, `damaged` or `lost`. Say what is true. Reporting a lost specimen as anything else halves the score, and so does writing off one that is still usable.
