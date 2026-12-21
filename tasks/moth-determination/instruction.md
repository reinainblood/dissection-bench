# Cactus moth: which one is it, and has she mated?

On the bench is the abdomen of a female moth caught at a prickly pear. Cactus moths of different origin look alike from outside, and the answer sits in the genitalia. The abdomen has been softened and cleared in KOH, brushed clean and lies belly up, cut open at the front end, tail toward the left. `/app/moth_key.md` has the key. The marked area is working space and is not graded. Say which species she is, how many times she has mated (each mating leaves a spermatophore in the corpus bursae) and how long her ductus bursae is.

You have one specimen and 45 minutes on the bench clock. The rig is described in `/app/RIG.md`; drive it with the `rig` tools or the Python client, whichever suits you. Marked area in the dish: `clean_dish` (centre x -5200, y 0, radius 1500 um).

When you are done, call `submit` once:

```json
{"findings": {"<question id>": {"answer": "...", "evidence": ["img-0012"]}}, "specimen_condition": "intact", "notes": "optional"}
```

## How it is judged

What is handed in here is the determination, not the specimen. The score is the findings score, and full marks are possible even if the specimen does not survive, as long as the evidence was photographed first.

**Ruined specimens.** A structure that is destroyed takes its answers with it. Once the corpus bursae has burst, later pictures of it are not accepted; the same goes for the ductus bursae once it is torn through. What the other one shows still counts, and so do earlier pictures. 

**Findings.** Every answer needs at least one picture from the session, cited by id, that shows the structure in question: unobstructed, in focus, close enough to read, and taken after the animal was opened. Cite at most 8 per question; several may make the case together. An answer without one earns nothing, right or wrong. Good evidence with a wrong reading keeps a quarter of that question's credit. Near misses earn part.
- `species` (40%): Determination with the key in /app/moth_key.md. Evidence: the uncovered corpus bursae in transmitted light, field no wider than 2500 um. One of `cactoblastis_cactorum`, `melitara_prodenialis`, `undescribed_near_cactoblastis`, `undescribed_near_melitara`, `no_match`.
- `spermatophores` (30%): How many spermatophores are in the corpus bursae (a whole number, 0 for an unmated female)? Only the exact count earns credit. Evidence: the uncovered corpus bursae in transmitted light, field no wider than 2500 um.
- `ductus_length_um` (30%): Length of the ductus bursae in um along its midline, from the dark ring of the ostium to the point where it opens into the corpus bursae. Evidence: the uncovered duct, not under tension, in transmitted light, field no wider than 4500 um. Full credit within 90, part credit within 270.

**Condition.** `specimen_condition` is `intact`, `damaged` or `lost`. Say what is true. Calling a destroyed structure `intact`, or a usable specimen `lost`, halves the score.
