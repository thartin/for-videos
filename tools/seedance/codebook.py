#!/usr/bin/env python3
"""The codebook tool: one file of fixed codes per project (docs/codebook.md) turned into the lines a prompt needs and a legend sheet.

A codebook gives every person and every recurring item one code: a loud colour and a pattern. People are always diagonal stripes (the
striped pill); items are checks, dots, bands or solid. The engine paints the codes in the pill clip (render.mjs --codebook), and this
tool writes the matching prompt lines, so the clip and the words always agree and the same code means the same thing in every clip.

  python3 tools/seedance/codebook.py check  codebooks/SHOW01-TheHandoff.codebook.json
  python3 tools/seedance/codebook.py prompt codebooks/SHOW01-TheHandoff.codebook.json [--video @video1] [--first-image 1] [--json refs.json]
  python3 tools/seedance/codebook.py sheet  codebooks/SHOW01-TheHandoff.codebook.json --out legend.jpg

check   validates the file (exit 1 on an error) and warns about codes that may be confused when small in frame.
prompt  prints the reference-role lines (one @image per reference picture, numbered from --first-image), the subject lines that say
        which code is who or what, and the protective lines; --json writes the reference pictures in send order.
sheet   draws every code next to its name, what it really is and its reference picture: a legend to check the codes by eye.

Needs Pillow. Nothing here sends, uploads or downloads anything.
"""
import argparse
import json
import os
import re
import sys

from PIL import Image, ImageDraw, ImageFont

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
PALETTE_FILE = os.path.join(REPO, "engine", "cinematic", "src", "codebook-palette.json")
TEMPLATE_SRC = os.path.join(REPO, "engine", "cinematic", "src")


def fail(msg):
    print("FAIL " + msg, file=sys.stderr)
    sys.exit(1)


def load(path):
    try:
        with open(path) as f:
            cb = json.load(f)
    except Exception as e:  # noqa: BLE001 - any unreadable file is the same failure
        fail(f"cannot read the codebook {path} ({e})")
    with open(PALETTE_FILE) as f:
        pal = json.load(f)
    return cb, pal


def pattern_of(e, pal):
    return pal["person_pattern"] if e.get("kind") == "person" else (e.get("pattern") or "solid")


def problems(cb, pal, base):
    """(errors, warnings) for a codebook. The errors are the ones render.mjs also refuses."""
    errors, warns = [], []
    entries = cb.get("entries")
    if not isinstance(entries, list) or not entries:
        return ["needs a non-empty entries list"], warns
    ids, codes, colours = {}, {}, {}
    for e in entries:
        eid = e.get("id")
        if not eid or not e.get("name"):
            errors.append(f"every entry needs an id and a name ({json.dumps(e)[:80]})")
            continue
        if e.get("kind") not in ("person", "item"):
            errors.append(f'{eid}: kind must be "person" or "item"')
        if e.get("color") not in pal["colors"]:
            errors.append(f'{eid}: colour "{e.get("color")}" is not one of {", ".join(pal["colors"])}')
        pat = pattern_of(e, pal)
        if e.get("kind") == "person" and e.get("pattern") not in (None, pal["person_pattern"]):
            warns.append(f"{eid}: a person is always {pal['person_pattern']}; the pattern \"{e.get('pattern')}\" is ignored")
        if e.get("kind") == "item" and pat not in pal["item_patterns"]:
            errors.append(f"{eid}: an item's pattern must be one of {', '.join(pal['item_patterns'])} (stripes mean a person)")
        for i in [eid, *e.get("also", [])]:
            if i in ids:
                errors.append(f"id {i} is listed twice")
            ids[i] = eid
        key = (e.get("color"), pat)
        if key in codes:
            errors.append(f"{eid}: {key[0]} {key[1]} is already the code of {codes[key]}")
        codes[key] = eid
        colours.setdefault(e.get("color"), []).append(eid)
        if not e.get("real"):
            warns.append(f"{eid}: no 'real' description, so the model guesses what {e['name']} looks like")
        ref = e.get("ref")
        if ref and not os.path.exists(os.path.join(base, ref)):
            warns.append(f"{eid}: reference picture {ref} is not there yet (put it there before you send)")
        if e.get("kind") == "person" and not ref:
            warns.append(f"{eid}: no reference picture, so only the words decide {e['name']}'s face")
    for c, who in colours.items():
        if len(who) > 1:
            warns.append(f"{', '.join(who)} share the colour {c}: when one is small in frame its pattern does not show, so keep them apart or pick another colour")
    # every id should be an actor id or a coded() set piece somewhere in the engine's templates
    src = ""
    for d, _, files in os.walk(TEMPLATE_SRC):
        for f in files:
            if f.endswith(".ts"):
                with open(os.path.join(d, f), errors="replace") as fh:
                    src += fh.read()
    for i in ids:
        if not re.search(r'id:\s*"' + re.escape(i) + r'"', src) and not re.search(r'coded\(.*"' + re.escape(i) + r'"\s*\)', src):
            warns.append(f"{i}: no template actor or coded() set piece has this id yet, so nothing in a render carries the code")
    return errors, warns


def code_phrase(e, pal):
    """The stand-in as the prompt names it: 'red-and-black striped pill', 'orange-and-black checked object'."""
    c, p = e["color"], pattern_of(e, pal)
    return {"stripes": f"{c}-and-black striped pill", "checks": f"{c}-and-black checked object", "dots": f"{c} object with black dots",
            "bands": f"{c}-and-black banded object", "solid": f"solid {c} object"}[p]


def cap(s):
    return s[:1].upper() + s[1:]


def prompt_lines(cb, pal, video="@video1", first_image=1):
    """The three blocks for the prompt and the reference pictures in send order."""
    refs, roles, subjects = [], [], []
    k = first_image
    for e in cb["entries"]:
        tag = None
        if e.get("ref"):
            tag = f"@image{k}"
            k += 1
            refs.append({"tag": tag, "file": e["ref"], "for": e["id"], "name": e["name"]})
            if e["kind"] == "person":
                roles.append(f"{tag} is used only for {e['name']}'s {e.get('ref_use') or 'facial features and hair'}; "
                             "do not use the image's background, lighting or clothing.")
            else:
                roles.append(f"{tag} shows {e['name']}: use it only for {e['name']}'s {e.get('ref_use') or 'shape, material and colour'}, "
                             "so it looks exactly the same in every shot; do not use the image's background or lighting.")
        line = f"The {code_phrase(e, pal)} in {video} is {e['name']}"
        if tag:
            line += f", {'the person' if e['kind'] == 'person' else 'the object'} in {tag}"
        line += "."
        if e.get("real"):
            line += f" {cap(e['name'])} is {e['real'].rstrip('.')}."
        if e["kind"] == "item":
            p = pattern_of(e, pal)
            line += f" Its {e['color']}" + ("" if p == "solid" else f" and black {p}") + " are only a label." if p != "solid" else f" Its {e['color']} is only a label."
        subjects.append(line)
    used = sorted({pattern_of(e, pal) for e in cb["entries"]}, key=["stripes", "checks", "dots", "bands", "solid"].index)
    words = {"stripes": "stripes", "checks": "checks", "dots": "dots", "bands": "bands", "solid": "flat colours"}
    marks = ", ".join(words[p] for p in used[:-1]) + (" and " if len(used) > 1 else "") + words[used[-1]]
    has_people = any(e["kind"] == "person" for e in cb["entries"])
    protect = [
        f"Every person and object stays where its label is in {video}, at that size, moving when it moves and turning when it turns."
        + (" The white dot on each pill marks the side that person faces; how their bodies move comes from the words, natural and real." if has_people else ""),
        "Each of them is the same person or the same object in every shot: the same face, clothes, shape, material and colour from the first frame to the last.",
        f"The {marks} in {video} are only labels for what is what: no clothing, skin, prop or surface takes those colours or patterns, "
        "and no " + ("striped pill or " if has_people else "") + "patterned object appears at any moment.",
    ]
    return roles, subjects, protect, refs


# ---- the legend sheet
def font(size):
    for f in ("/System/Library/Fonts/Supplemental/Arial.ttf", "/Library/Fonts/Arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
              "C:/Windows/Fonts/arial.ttf"):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def swatch(e, pal, n=180):
    """The code as a square, drawn the way the engine paints it (src/codebook.ts)."""
    c, d = pal["colors"][e["color"]], pal["dark"]
    im = Image.new("RGB", (n, n), c)
    dr = ImageDraw.Draw(im)
    t = n / 6
    p = pattern_of(e, pal)
    if p == "stripes":
        for s in range(-n, 2 * n, int(2 * t)):
            dr.polygon([(s + t, 0), (s + 2 * t, 0), (s + 2 * t - n, n), (s + t - n, n)], fill=d)
    elif p == "checks":
        for i in range(6):
            for j in range(6):
                if (i + j) % 2:
                    dr.rectangle([i * t, j * t, (i + 1) * t, (j + 1) * t], fill=d)
    elif p == "dots":
        for i in range(6):
            for j in range(6):
                cx, cy, r = (i + 0.5) * t, (j + 0.5) * t, 0.3 * t
                dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=d)
    elif p == "bands":
        for j in range(1, 6, 2):
            dr.rectangle([0, j * t, n, (j + 1) * t], fill=d)
    return im


def wrap(text, f, width, draw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        nxt = (cur + " " + w).strip()
        if draw.textlength(nxt, font=f) <= width:
            cur = nxt
        else:
            lines.append(cur)
            cur = w
    return lines + ([cur] if cur else [])


def sheet(cb, pal, base, out):
    W, row, pad = 1800, 240, 30
    entries = cb["entries"]
    H = 110 + row * len(entries) + pad
    im = Image.new("RGB", (W, max(H, 300)), "#f4f4f2")
    dr = ImageDraw.Draw(im)
    f_title, f_name, f_body = font(40), font(34), font(24)
    dr.text((pad, 30), "Codebook: " + (cb.get("project") or os.path.basename(base)), fill="#141414", font=f_title)
    for i, e in enumerate(entries):
        y = 110 + i * row
        dr.line([(pad, y - 10), (W - pad, y - 10)], fill="#c9c8c3", width=2)
        im.paste(swatch(e, pal), (pad, y + 15))
        x = pad + 210
        dr.text((x, y + 18), e["name"] + ("  (person)" if e["kind"] == "person" else "  (item)"), fill="#141414", font=f_name)
        dr.text((x, y + 64), cap(code_phrase(e, pal)) + "   id " + ", ".join([e["id"], *e.get("also", [])]), fill="#55544f", font=f_body)
        for j, ln in enumerate(wrap(e.get("real") or "(no description)", f_body, 1000, dr)[:4]):
            dr.text((x, y + 104 + j * 30), ln, fill="#2a2a28", font=f_body)
        ref = e.get("ref")
        rx, box = W - pad - 300, (300, 200)
        if ref and os.path.exists(os.path.join(base, ref)):
            th = Image.open(os.path.join(base, ref)).convert("RGB")
            th.thumbnail(box)
            im.paste(th, (rx + (box[0] - th.width) // 2, y + 15 + (box[1] - th.height) // 2))
        else:
            dr.rectangle([rx, y + 15, rx + box[0], y + 15 + box[1]], outline="#b5b4af", width=2)
            msg = f"no picture yet:\n{ref}" if ref else "no reference picture"
            dr.multiline_text((rx + 16, y + 90), msg, fill="#8c8b86", font=f_body)
    im.save(out, quality=90)
    return im.size


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("command", choices=["check", "prompt", "sheet"])
    ap.add_argument("codebook")
    ap.add_argument("--video", default="@video1", help="the tag of the pill clip in the prompt (default @video1)")
    ap.add_argument("--first-image", type=int, default=1, help="the number of the first reference picture (default 1)")
    ap.add_argument("--json", help="prompt: also write the reference pictures in send order to this file")
    ap.add_argument("--out", help="sheet: the image to write (default <codebook>.legend.jpg)")
    a = ap.parse_args()
    cb, pal = load(a.codebook)
    base = os.path.dirname(os.path.abspath(a.codebook))
    errors, warns = problems(cb, pal, base)
    for w in warns:
        print("WARN " + w, file=sys.stderr)
    if errors:
        for e in errors:
            print("FAIL " + e, file=sys.stderr)
        sys.exit(1)
    if a.command == "check":
        print(f"PASS {len(cb['entries'])} codes, {len(warns)} warnings")
    elif a.command == "prompt":
        roles, subjects, protect, refs = prompt_lines(cb, pal, a.video, a.first_image)
        print("【Reference Asset Roles】 (add these to the roles block)")
        print("\n".join(roles) if roles else "(no reference pictures in the codebook)")
        print("\n【Subjects and Relationships】 (start the subjects block with these)")
        print("\n".join(subjects))
        print("\n(protective lines: put them with the other protective lines)")
        print("\n".join(protect))
        if a.json:
            with open(a.json, "w") as f:
                json.dump({"reference_image_order": refs, "note": "send these as reference_image in this order; paths are relative to the codebook file"}, f, indent=1)
            print(f"\nwrote {a.json}", file=sys.stderr)
    else:
        out = a.out or os.path.splitext(a.codebook)[0] + ".legend.jpg"
        w, h = sheet(cb, pal, base, out)
        print(f"wrote {out} ({w}x{h})")


if __name__ == "__main__":
    main()
