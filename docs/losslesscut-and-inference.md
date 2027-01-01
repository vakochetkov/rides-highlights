# LosslessCut, local AI and paid video analysis

[Project snapshot](README.md) · [June recovery notes](../notes/recovery.md)

**Use LosslessCut plus local analysis for a straightforward ride recap.** The model runs outside LosslessCut. It proposes source intervals; the rider chooses what belongs in the edit. A second editor is optional. The rider found no worthwhile gain from Pegasus; keep selection local.

## Minimal workflow with the files already on disk

1. Open `recovery/Review.html` from the configured project folder. Pick a date. Review **New picks**, then **Earlier shortlist** on the same page. Keep and trim what you want. This lets one new set of votes cover both lists. It does **not** import votes already made on other pages.
2. Back up the votes and click **Kept CSV · this day**. This merges overlapping kept intervals for that day. `Shortlist.csv` in the recovery folder contains the supplement only; it is not the combined list of your keepers. Use one CSV per original.
3. Open the matching **full-day original** in LosslessCut, not `Highlights.mp4` or a `road-*.mp4` reference. Import the project/segments as **CSV in seconds**. The format is headerless `start,end,label`, with one interval per line. Check that the first and last cuts land on the intended events. If a new source starts at zero, it needs its own project.
4. Preview adjacent cuts, trim or remove repeats, then export as separate clips or merge the selected segments chronologically. Save to a new destination. For a simple ride watch-through, stop here.
5. Check the exported starts and sound, not just the markers. A normal lossless cut can start at the previous keyframe. In the July material, keyframes were about four seconds apart. That is enough to spoil the timing of a short overtake. Try experimental Smart Cut on a few representative excerpts before relying on it. If precise cuts, stabilization, horizon keyframes, grading or sound mixing matter, take the original-time edits into an editor such as Resolve Free **before flattening**. Do not expect those changes to be lossless stream copies.

See the upstream [CSV description](https://github.com/mifi/lossless-cut/blob/master/docs/index.md#csv-files), [features](https://losslesscut.app/docs/features) and [keyframe limitations](https://losslesscut.app/docs/troubleshooting). The CSV schema was checked against the documentation; the local desktop import/export workflow still needs a hands-on test. No plugin, API listener or model inside the editor is needed.

## Filmora as an optional finishing editor

The Windows installation is registered as Filmora 15.4.2. [Wondershare documents native project imports](https://filmora.wondershare.com/guide/import-subprojects.html) for `.wfp` and `.wfpbundle`. Do not assume the current FCP 7 XML imports into Filmora. No public first-party MCP integration was identified in the editor documentation reviewed.

- [SkieAdmin/FilmoraMCP-Server](https://github.com/SkieAdmin/FilmoraMCP-Server) controls the visible Windows editor. It includes a Filmora 15 profile, but its published live checks are on 13.6.13, not an end-to-end 15 edit.
- [itsfalcoscales/filmora-mcp](https://github.com/itsfalcoscales/filmora-mcp) edits copies of saved projects, including certain linked single-source cuts. The WFP format is undocumented. Its [desktop profile](https://github.com/itsfalcoscales/filmora-mcp/blob/main/docs/compatibility.md) targets 16.2.1. Neither tool has been installed or tested here.

For now, export **separate** approved clips from LosslessCut and import them into Filmora if needed. This preserves separate shots but not the full original timeline handles. If native automation becomes worthwhile, first test three non-adjacent cuts on a disposable copy of a single-source project, checking exact in/out points, linked sound and reopening in Filmora 15. Do not automate the whole trip before that works.

## Which model is worth running?

| Task | First choice | Why |
|---|---|---|
| Find likely events across hours | Local image embeddings, object tracks, optical flow and optional cleaned GPX | Cheap to reuse; precise source positions; can recover candidates outside a language model's shortlist. |
| Decide what a stop or encounter contains | Inspect ordered frames or a short continuous clip around a proposed event | A station sign is not a fill-up. Compare arrival, activity and departure, and allow an uncertain result. |
| Choose which of two similar bends belongs in the film | Rider review on the same footage | A model's confidence is not the rider's taste. |
| Finish the film | LosslessCut for cuts; a timeline editor for effects and audio | A video-understanding model does not stabilize, grade or mix the original by describing it. Generating replacement footage is not the goal. |

The existing Qwen3-VL 2B is useful as a second opinion, not a gatekeeper. On one [three-minute Dive Clip test](../notes/equal-input.md), the combined tool and model kept 166.5 s and gave 23 of 24 cuts the same 9/10 score. That was one unrepresentative segment, not a verdict on all video models. It was poor discrimination for this task. The separate June pipeline also made mistakes on landmarks and encounters.

Before changing models, test a sequence of frames from a **broader time window** with a concrete question: for example, “At which source times is the rider actually working at the tank, rather than just passing a station?” Record the evidence and uncertainty. A more capable local vision model may help here, but no larger model has been benchmarked on this GPU in this project. A reranker can never recover a scene excluded from its inputs.

## Paid inference decision

**Do not pursue Pegasus for this workflow.** The rider tried it independently and reported similar, just-okay results that did not justify paying. This is editorial feedback, not a controlled benchmark; the exact version and test inputs were not recorded here.

The earlier estimate below is for [Twelve Labs Pegasus 1.6 Analyze](https://www.twelvelabs.io/pricing), not a statement about the version tested. At the public pay-as-you-go rate checked for this snapshot, video input is **USD 1.75/hour**, text output **USD 7.50 per million tokens**, and uploaded asset storage **USD 0.065/GB per month**, prorated. Verify pricing, limits, data retention and account terms before any test.

| Material sent once | Video input only |
|---|---:|
| 20 continuous excerpts × 90 seconds | $0.88 |
| One 4–8 hour ride | $7–14 |
| June 17–21 originals, about 16 h 03 min | $28.10 |

These are duration × rate calculations, **not actual charges or an all-in quote**. Repeated calls, outputs, storage and other fees can change the total. Lowering resolution helps upload size and storage, not this duration-based input rate. Sending only the local winners is cheaper but cannot measure what was missed. A generic shot-boundary service is a poor substitute: a helmet camera can record many interesting events without a single edit.

## Archived comparison protocol

**Not run by this project. No repeat Pegasus trial planned.** This design can also compare two local selectors. Use a different ride or untouched time spans. Before seeing any model output, the rider marks key events and their preferred boundaries. Include uneventful roads, a station drive-by or wash bay, real stops, dusk curves and acceleration. Mix independently sampled continuous footage with known difficult examples. Report the two groups separately; a curated challenge set is not a full-day accuracy estimate.

- Compare local selection with local selection plus paid analysis on **the same 20 continuous 90-second excerpts**, not stitched highlights. For discovery, let the paid model see each whole excerpt, not just existing proposals. Keep source timing, any GPS assistance and total suggested viewing time consistent. Allow abstention and hide selector names.
- Count distinct must-have events recovered, false alarms, time spent reviewing and how often the rider had to extend the start or end. Count duplicate proposals for the same event once. Unmarked is not rejected.
- Suggested decision rule: proceed to a second ride only if the paid pass adds at least **two genuinely missed events** at the same review budget, or cuts review time by **25%** without losing must-have events. These are proposed thresholds, not measured improvements. Better descriptions alone do not justify recurring cost.
- **Ask first.** Even proxies may reveal faces, plates, home locations and timestamps. Do not transmit originals, GPS or private votes. Agree on the exact clips, redactions, provider, retention and spending cap before using any remote endpoint. The project scripts did not upload footage or purchase inference.
