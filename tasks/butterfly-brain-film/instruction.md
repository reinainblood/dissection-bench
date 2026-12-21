# Butterfly brain: from the film to a program

`/app/film/butterfly_brain_adult.mp4` shows a person doing this dissection by hand (Yi Peng Toh, Emilie Dion, Antonia Monteiro, National University of Singapore, CC BY 4.0, doi:10.5281/zenodo.4911256). It is the part of their film that shows an adult (the first 5:50, scaled to 720p, sound removed). The fixing step in the middle has already been done to your specimens. Work out from it what they do, in what order and why, and write a program that does the same job on the rig by itself.

The specimens are the heads of adult butterflies (*Bicyclus anynana*). Antennae are still on; palps and proboscis are gone, the scales are scraped off and the tissue has been fixed overnight. The head lies face up, antennae pointing away from you. They come from a mosaic eye-colour knockout, so the two eyes of one animal can differ. From each one the lab wants the whole brain, central brain with both optic lobes still attached, clean and white: no cuticle, no eye pigment, no capsule, as few air tubes on it as you can manage, resting in the clean drop. And four answers read from what you uncover.

## What to hand in

`/app/oracle.py`, run as `python3 oracle.py` from a copy of `/app`. Each run gets a fresh specimen you have not seen, 40 minutes of bench clock and 25 minutes of wall time, and has to end by calling `rig.submit(...)`. The specimens differ in size, direction, position, tissue strength and condition, so the program has to look at what it is working on. It is run on 5 specimens and the score is the mean. Python 3.12 with numpy, scipy, OpenCV, Pillow and scikit-image is there, as in this container; there is no network.

To practise, you have the same rig with 3 specimens of your own: `new_specimen` (number 1 to 3) puts a fresh one under the microscope as often as you like. Practice is not scored and shows no score; only the program counts. The rig is described in `/app/RIG.md`. You have four hours for all of this. When they are over the session ends, and whatever is at `/app/oracle.py` at that moment is what gets run, so keep a working version there. Marked area in the dish: `clean_drop` (centre x 2500, y -2000, radius 1100 um).

`rig.submit` takes:

```json
{"findings": {"<question id>": {"answer": "...", "evidence": ["img-0012"]}}, "specimen_condition": "intact", "notes": "optional"}
```

## How each run is judged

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
