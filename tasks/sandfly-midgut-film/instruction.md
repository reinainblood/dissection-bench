# Sand fly midgut: from the film to a program

`/app/film/sandfly_midgut.mp4` shows a person doing this dissection by hand (Barbora Vojtkova, Charles University (CLIMOS), CC BY 4.0, doi:10.5281/zenodo.18303014). The clip is 99 seconds long, has captions and ends with a labelled picture of the result. Work out from it what they do, in what order and why, and write a program that does the same job on the rig by itself.

The specimens are female sand flies (*Phlebotomus papatasi*) from an infection experiment: dead, in saline, belly down, head toward the right. From each one the lab wants the midgut in one piece, from the stomodeal valve (the thickened ring at the front end) to where the hindgut begins, lying in the saline drop, and three answers read from it. Hindgut, Malpighian tubules, crop and a bit of foregut may stay attached. Parasites, if there are any, carry a violet stain that shows in transmitted light.

## What to hand in

`/app/oracle.py`, run as `python3 oracle.py` from a copy of `/app`. Each run gets a fresh specimen you have not seen, 40 minutes of bench clock and 25 minutes of wall time, and has to end by calling `rig.submit(...)`. The specimens differ in size, direction, position, tissue strength and condition, so the program has to look at what it is working on. It is run on 5 specimens and the score is the mean. Python 3.12 with numpy, scipy, OpenCV, Pillow and scikit-image is there, as in this container; there is no network.

To practise, you have the same rig with 3 specimens of your own: `new_specimen` (number 1 to 3) puts a fresh one under the microscope as often as you like. Practice is not scored and shows no score; only the program counts. The rig is described in `/app/RIG.md`. You have four hours for all of this. When they are over the session ends, and whatever is at `/app/oracle.py` at that moment is what gets run, so keep a working version there. Marked area in the dish: `saline_drop` (centre x -4700, y -600, radius 1250 um).

`rig.submit` takes:

```json
{"findings": {"<question id>": {"answer": "...", "evidence": ["img-0012"]}}, "specimen_condition": "intact", "notes": "optional"}
```

## How each run is judged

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
