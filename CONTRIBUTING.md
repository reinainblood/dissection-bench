# Contributing

**This is a preview.** Ten tasks on six insects, built in one go, with single model runs and no review yet by anybody who does these dissections for a living. It works,
and parts of it are surely wrong. We are looking for people to build the full benchmark with: more animals, vertebrates too, more techniques, better tissue, harder questions, and
somebody to tell us where an entomologist would wince.

You do not need to know anything about machine learning to be useful here. If you have ever ruined a specimen, you are qualified.

## Wanted: people from the field, to watch robots dissect

This is the help we need most. Models have dissected these animals, and every session can be replayed from start to end with the model's own reasoning beside it. Our grader gave each
one a score. We want somebody who has held the forceps to say whether that score is fair.

We cannot pay you. You get credit by name if you want it, our real gratitude, and good karma, which in our experience is how anybody ever got a second specimen.

**How it goes**

1. Pick a replay on the website, or ask for one: sand fly midgut, butterfly brain, fruit fly larva or ovaries, ant brain, moth genitalia.
2. Watch it. Skip what is boring.
3. Open an issue called `Review: <animal>, <model>` and answer what you can:

```
What I have dissected, roughly how often:

Would you have accepted this specimen from a student?         yes / no / it depends, because
Where did it go wrong, if it did (time in the replay)?
Does the tissue behave? What tears too easily, or not easily enough?
Is the damage real damage, or would nobody care?
Look at the pictures it cites. Would you accept them as evidence?
Is the score too harsh, too kind, or about right?
Anything that made you wince:
May we name you?                                              yes, as / no
```

One answer is worth sending. You do not have to fill in all of it. No GitHub account? Write to [hive@hivefidelity.ai](mailto:hive@hivefidelity.ai) instead.

## Wanted: critics

Tell us why this is the wrong thing to measure, or measured wrongly. The useful kind of issue names the rule, shows what happens, and says what a fair result would have been. We keep a
list of the mistakes people and models have found, with what changed, on the website under *The verifier, taken apart*. You will be on it.

Leaks count double: if you can get credit without doing the work, we would love to see how.

## Wanted: animals, techniques, tasks

Read [TASK-SPEC.md](TASK-SPEC.md) first. The short version:

1. **Open an issue before you build.** Say which animal, which dissection, and which film. Ten minutes there can save you a week.
2. **Bring the human evidence.** You may build with agents as much as you like; most of what is here was built that way. But the biology has to come from people. Every submission needs a
   film of a person doing that dissection, and what supports it: timestamps, protocols, papers, scans, your own bench pictures, and somebody who has done it and has looked at the
   result. Use [evidence/TEMPLATE.md](evidence/TEMPLATE.md). Without it we cannot accept a task, however good the code is.
3. **Build it.** [SPECIMEN-GUIDE.md](SPECIMEN-GUIDE.md) explains how to make tissue that tears where it should.
4. **Check it, and show us the misses too.** `python check.py <animal>` runs good and bad hands on fresh animals and costs no model tokens.
5. **Say what agents did.** Which models, for which parts, and who checked it. A person signs for every submission and can answer questions about it.

Good first animals are ones with a clear, openly licensed film: earthworm, crayfish, squid, cockroach, honey bee, mosquito. We have not checked which of them have one.

## Wanted: builders

The engine (`core/`, Rust) has a list of things it cannot do yet: skin and fascia under tension, fluid, animals larger than about 22,000 particles, a specimen that is put in the
fridge and taken out again next week. The rig (`rig/`) and the grader are plain Python.

## Setting up

Python 3.13 and Rust; Docker for building the sandbox engine; Harbor and a cloud account only if you run tasks at scale.

```bash
pip install numpy==2.2.6 scipy==1.16.2 pillow==11.3.0 opencv-python-headless==4.12.0.88 scikit-image==0.25.2
cd core && cargo build --release && cd ..
python check.py sandfly                      # good and bad hands on eight fresh flies
python pack.py sandfly-midgut                # write the Harbor task
harbor run -p tasks/sandfly-midgut -a oracle -e docker
```

Two rules for code: a change to the engine must not change what tissue does on another processor (`python preflight.py` proves it), and a change to the grader needs the session that shows
why it was wrong.

## Before you open a pull request

- [ ] `evidence/<animal>.md` is complete, and the film's licence allows what we do with it
- [ ] `check.py` has run, and its result is in the pull request, misses included
- [ ] The reference solves every animal that ships; an agent that does nothing scores 0
- [ ] The instructions name the state to reach, not the method, and everything that is graded
- [ ] Two model runs read from start to end next to their scores, with what you found. Attach transcripts only of models whose terms let you publish them
- [ ] What agents did, and the name of the person who answers for it
- [ ] No animal was killed for this; for vertebrates, where it came from and under which approval

## Licence

Code, animals, procedures and texts are under the [Apache License 2.0](LICENSE), and so is what you contribute. Films, pictures and data keep the licence of the people who made them: CC BY
or CC0 if we are to ship them. List them in [THIRD-PARTY.md](THIRD-PARTY.md).

## How we talk

Like people who share a bench. Be blunt about the work and kind to whoever made it.
