# Codebooks

One codebook per project: a fixed code (a colour and a pattern) for every person and every recurring item, used by the render, the prompt lines and the legend sheet. How it works and every field: [docs/codebook.md](../docs/codebook.md).

| File | What it is |
|---|---|
| `SHOW01-TheHandoff.codebook.json` | The example: Alex, Mara, the suitcase, the drone and the sheet of paper of the 30 s Handoff film. |

Reference pictures go in `refs/` next to the codebook (not shipped: use your own photos, and only of people who agreed). The tool warns about any picture that is not there yet.

```bash
python3 tools/seedance/codebook.py check  codebooks/SHOW01-TheHandoff.codebook.json
python3 tools/seedance/codebook.py prompt codebooks/SHOW01-TheHandoff.codebook.json
python3 tools/seedance/codebook.py sheet  codebooks/SHOW01-TheHandoff.codebook.json --out legend.jpg
```
