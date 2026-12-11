# The codebook: one fixed code per person and per recurring item

The pill clip already fixes where each person stands, how they move across the set and which way they face; the model animates the bodies. The codebook does the same for **recurring items** (a suitcase, a drone, a car, a cup), and makes every code fixed for a whole project. Each person and item gets one code, a loud colour and a pattern. The same code means the same thing in every shot and every clip, and a reference picture can be tied to each one.

Nothing about sending changes: the coded clip is still the `reference_video`, Seedance 2.5 still makes the real people and places, and the clip is still a soft reference (the model is told, not forced). The codebook adds three things:

1. **The render** paints every coded person and item in its code (`render.mjs --codebook`, or `tools/render-pill.sh <ID> --codebook <file>`).
2. **The prompt lines** are written from the same file (`tools/seedance/codebook.py prompt`), so the clip and the words always agree.
3. **A legend sheet** shows every code next to its name, what it really is and its reference picture (`tools/seedance/codebook.py sheet`).

Without `--codebook` a render is unchanged: the same frame renders pixel for pixel as before.

<p align="center"><img src="assets/codebook-SHOW01-stills.jpg" alt="Six coded frames of SHOW01: Alex red stripes, Mara yellow stripes, the suitcase orange checks, the drone cyan with black dots, the paper solid purple" width="90%"></p>
<p align="center"><sub>SHOW01 rendered with <code>codebooks/SHOW01-TheHandoff.codebook.json</code>: the same five codes in every shot.</sub></p>

## The codes

| Who or what | Pattern | Colours |
|---|---|---|
| A person | diagonal stripes (the striped pill, as before) | any colour below |
| An item | `checks`, `dots`, `bands` or `solid` (stripes are kept for people) | any colour below |

Colours: `red`, `yellow`, `green`, `blue`, `magenta`, `orange`, `cyan`, `purple`, `lime`. The first seven are the stand-in colours the gallery prompts already use. They live in `engine/cinematic/src/codebook-palette.json`, read by the engine, `render.mjs` and the tool, so the three always agree.

An item keeps its own rough shape (a box for a case, a quadcopter for a drone) and is painted in its code. The pattern sits in the item's own space, so it moves and turns with the item, and it is sized to the item: about six squares, dot cells or bands across its longest side. That way it reads the same in a wide shot and a close-up.

## Write a codebook

One JSON file per project. The example is `codebooks/SHOW01-TheHandoff.codebook.json`.

```json
{
  "project": "The Handoff",
  "entries": [
    { "id": "ALEX", "kind": "person", "name": "Alex", "color": "red",
      "real": "a man in his thirties in a dark navy bomber jacket", "ref": "refs/alex.jpg", "ref_use": "facial features and hair" },
    { "id": "CASE", "kind": "item", "name": "the suitcase", "color": "orange", "pattern": "checks",
      "real": "a battered brown leather suitcase with brass clasps", "ref": "refs/suitcase.jpg" }
  ]
}
```

| Field | Meaning |
|---|---|
| `id` | The actor id in the template (`ActorSpec.id`), or the id given to a set piece with `coded(obj, "ID")` (below). Use the same id for the same thing in every template of the project. |
| `also` | More ids that are the same real thing, for example a coat worn in one shot (`COAT`) and lying on a table in the next (`COATHEAP`). They share the code. |
| `kind` | `person` or `item`. |
| `name` | How the prompt names it: `Alex`, `the suitcase`. |
| `color` | One of the nine colours. |
| `pattern` | Items only: `checks`, `dots`, `bands` or `solid` (default `solid`). A person is always stripes. |
| `real` | What it really is, in words. The prompt says it. Without it the model guesses. |
| `ref` | A reference picture, relative to the codebook file. For a person, their face photo. For an item, a photo of the real thing. Optional. |
| `ref_use` | What the picture is used for. Default: "facial features and hair" for a person, "shape, material and colour" for an item. |

Rules, checked by both `render.mjs` and `codebook.py check`:

- No two entries share a code (colour and pattern together), and no id is listed twice.
- An item never uses stripes: stripes always mean a person.
- Warning: two entries that share a colour. When an item is small in frame its pattern does not show and only the colour reads, so keep colours apart where you can.
- Warning: an id that no template actor and no `coded()` set piece uses, so nothing in a render would carry that code.

## Make an item a coded item

- **A prop that moves or acts** is an actor with `kind: "prop"`; its `id` is what the codebook names. Nothing else to do. A prop in the codebook takes its code in place of its `label` colour.
- **A set piece** built inside a world (a parked car, a table) is marked in the template's build code:

```ts
import { coded } from "../codebook";
w.add(coded(car(GREY.set), "CAR"));     // painted in the CAR code in a --boxes render
```

## Render the coded pill clip

```bash
cd engine/cinematic
tools/render-pill.sh SHOW01-TheHandoff --codebook ../../codebooks/SHOW01-TheHandoff.codebook.json
#   -> .work/out/pill/SHOW01-TheHandoff.coded.pill.mp4  (the plain clip is never overwritten)
```

A relative `--codebook` path is read from the folder you run the script in. The codes are painted only in a `--boxes` render, which is what `render-pill.sh` makes. A codebook with an error stops the render before anything is drawn.

## Write the prompt lines

```bash
python3 tools/seedance/codebook.py prompt codebooks/SHOW01-TheHandoff.codebook.json --json refs.json
```

It prints three blocks to put in the prompt (`docs/prompt-anatomy.md` says where each goes):

- **Reference roles**: one line per reference picture, numbered `@image1`, `@image2`, and so on. Use `--first-image 3` if two other pictures, such as a mood picture, come first.
- **Subjects**: which code is who or what, what it really is, and that its colour and pattern are only a label. For example: "The orange-and-black checked object in @video1 is the suitcase, the object in @image2. The suitcase is a battered brown leather suitcase with brass clasps. Its orange and black checks are only a label."
- **Protective lines**: every person and object stays where its label is, at that size, moving when it moves and turning when it turns; each is the same in every shot; and no label colour, pattern or pill appears in the result.

`--json` writes the reference pictures in send order, to upload as `reference_image` (`docs/tein-endpoint.md`). Every picture counts toward the request's image limit.

## The legend sheet

```bash
python3 tools/seedance/codebook.py sheet codebooks/SHOW01-TheHandoff.codebook.json --out legend.jpg
```

<p align="center"><img src="assets/codebook-SHOW01-legend.jpg" alt="The legend sheet of the SHOW01 example codebook" width="70%"></p>

It is for people: to check the codes by eye and to share what each code means. It is not sent. Whether sending it as an extra reference picture helps is UNPROVEN. Test: send one coded clip twice, with and without the legend as a picture, and compare the items.

## What it does not do

- The clip is still a soft reference. Seedance is told where things are and usually follows, but nothing forces a pixel. Check every draft against the clip (`tools/seedance/compare.py`, `cut_pairs.py`) before you finalize, as before.
- UNPROVEN: that item codes keep items more consistent from shot to shot than the flat `label` colours did. No coded clip has been sent yet. Test: send SHOW01 with the codebook and with the plain clip, same prompt otherwise, and compare the suitcase and the drone across the cuts with `cut_pairs.py`.
- Tiny items (a key, a ring) show only their colour in a wide shot. Give them a colour no other entry uses.
