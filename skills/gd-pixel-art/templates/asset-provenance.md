# Asset provenance (template)

Keep one table per game (for example next to the art folder) and one sidecar JSON per AI-made image. The table answers "where did every shipped pixel come from, and may we ship it"; the sidecars are the evidence behind the AI rows and the input for a store's AI content disclosure.

## Provenance table

| Asset or folder | Source | Tool / model (version) | Licence or terms | AI used | Ships | Recipe | Approved (sheet) |
|---|---|---|---|---|---|---|---|
| `<art/units/foot_soldier.png>` | code | `<bake script>` | own | no | yes | `<script + args>` | `<sheet path>` |
| `<art/buildings/house_a.png>` | 3D render + code | `<3D tool>`, `<bake script>` | own models | no | yes | `<scene + script>` | `<sheet path>` |
| `<art/portraits/person_a.png>` | AI + code | `<model id, GA version>` | `<terms name + link>` | yes: `<what part>` | yes | `<sidecar path>` | `<sheet path>` |
| `<art/temp/placeholder_b.png>` | AI (reference tool) | `<tool>` | reference only | yes | **no (temporary)** | — | — |

Source values: `code`, `3d`, `hand`, `ai`, `hired`, `cc` (name the CC licence), or a mix (`ai + code`). Ships = `no` for anything temporary; a build check fails if a `no` file is packed.

## AI declaration sidecar

One file per AI image, next to the raw original in the external store, with a copy or a summary in the repo. Example (`<name>.ai.json`):

```json
{
  "asset": "art/portraits/person_a.png",
  "model": "<provider model id>",
  "model_version": "<GA version, not a preview>",
  "terms": "<terms name and URL, date read>",
  "region": "<API region, if the terms depend on it>",
  "date": "<YYYY-MM-DD>",
  "prompt": "<the exact prompt>",
  "negative_prompt": "<if any>",
  "inputs": ["<style sample path (clean chain)>", "<layout or mask path>"],
  "seed": "<if known>",
  "outputs_kept": "<which of the generations was picked>",
  "edits_after": ["pixel fixer: grid detect + one colour per cell", "palette lock by zone", "inner lines thinned", "outline"],
  "used_for": "<in-game portrait | store art | marketing>",
  "ships": true,
  "raw_location": "<external store path>",
  "thumbnail": "<small copy in the repo>",
  "cost": "<API cost of the run, if logged>"
}
```

Rules:
- Every input image in `inputs` must itself be inside the clean chain (own work, licensed, or AI from an allowed model with its own sidecar). Output from a reference-only tool never appears here.
- No other games' art, game titles or living artists' names in `prompt` or `inputs`.
- An aggregate list of all sidecars (one JSON array or a table) makes the store disclosure a copy job.
- Re-read `terms` before the store page opens; record the date read.
