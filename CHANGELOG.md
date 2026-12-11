# Changelog

## 0.2.0
Codes for people and recurring items.
- A project codebook (`codebooks/`, [docs/codebook.md](docs/codebook.md)) gives every person and recurring item one fixed code, a colour and a pattern: people keep the striped pill in their colour; items are painted in checks, dots, bands or solid on their own shape, sized to the item, and turn with it. Set pieces join with `coded(obj, id)`.
- `render.mjs --codebook` and `tools/render-pill.sh <ID> --codebook <file>` paint the codes (written as `<ID>.coded.pill.mp4`). A codebook with an error stops the render. Without a codebook a render is pixel-identical to 0.1.0.
- `tools/seedance/codebook.py`: `check`, `prompt` (reference, subject and protective lines with `@image` numbering) and `sheet` (a legend). The palette is shared in `engine/cinematic/src/codebook-palette.json`.

## 0.1.0
First public version.
- The engine: three.js inside Remotion, the striped stand-ins (the pin, and the single capsule of the first gallery clips), rigs, post chain, checks. The CC0 rig ships in `engine/cinematic/public/kit/`. A clean checkout renders a pill clip.
- 137 templates, each with its three.js code, pill clip, poster, README and `sent.json`; 93 have the prompts that were sent (238 prompt files) and 92 have Seedance results (release downloads).
- 24 environments, the gallery, the method and the why pages, the 137 answered questions.
- The `cinematic-previs` skill (camera and cut rulebook, stills-first QA). The camera-control MCP and skill are a separate project.
Known gaps are in `docs/known-limits.md`.
