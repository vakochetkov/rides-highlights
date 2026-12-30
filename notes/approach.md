# Earlier June recordings and editorial handoff

The June 17 (3:44:48) and June 18 (2:17:52) Novatek recordings use their own `approach/Review.html`, thumbnails, source-relative CSVs, 1080p renders, and browser storage key. June 19–21 stay under `trip/`. No June 16 day file was found in this archive. Signs, conditions and arrival views suggest June 17 was the approach to Ryazan. There is **no matching GPX** for either recording. No city location, measured acceleration, turn angle or road speed is derived from the video alone.

## Selection

The [deep trip pipeline](trip-review.md) uses continuous references, wide CLIP, Butterfly classic and adapted CLIP, AI-autoedit prompt scoring, motion and technical analysis, dense vehicle/rider tracks and local Qwen checks. Ride Storyteller GPX turns, GoPro POV speed, GPS smooth-riding and measured pull detection abstain without a track. Camera motion may support a possible pass but cannot establish its direction or clearance. Local `markers.json` lists `[original_start_s, original_end_s, title]` intervals seen during source inspection (rain, a sign, twilight, an illuminated bridge and rural stops). These are marked as editorial rather than detector hits. A window must fit a continuous camera span, may be shortened at recording interruptions and has a 40-second limit. `editor.json` can reprioritize or retitle a moment without removing any detector's alternatives. Both files are local only.

## Rebuilding locally

On the configured Windows PC, wait for any running batch to finish. The environment variable selects the **entire scope**, not just a filter. PowerShell from the repository root:

```powershell
$env:RIDE_TRIP = 'approach'
$python = '.\.vision\Scripts\python.exe'
# Only for a fresh input without a first-pass cache:
$files = Get-ChildItem ..\novatek\Movie\2026061[78]*.mp4
& $python -X utf8 ride_batch.py @($files.FullName)
# Deep selection; see trip-review.md for prerequisites and cache rules.
& $python -X utf8 trip_run.py
& $python -X utf8 trip_render.py
& $python -X utf8 premiere.py 20260617
& $python -X utf8 premiere.py 20260618
& $python -X utf8 trip_report.py --page-only
Remove-Item Env:RIDE_TRIP
```

The existing five source files are not renamed or rewritten. To export selected, trimmed choices instead of the shortlist, use **Kept CSV** in the review, then run `premiere.py 20260617 --csv "<path to 20260617-kept.csv>"` with the project Python. The exporter requires the matching day prefix, checks media identity, rejects overlapping, reversed and out-of-range cuts and does not overwrite an existing custom XML.

## Premiere Pro

Start a new project, **File → Import** the day's `Premiere.xml` (Final Cut Pro 7 interchange, not FCPXML). Keep the original MP4 available on its current path, or relink it. Each cut is a linked video/audio pair on V1/A1, with original source handles, chronological sequence frame positions, 1920×1080 progressive 30 fps video, 32 kHz mono source sound and a 48 kHz sequence. This is an editable rough cut, not an `.prproj` or a graded, stabilized, mixed or upscaled export. Check import warnings and inspect decisions near the start, middle and end before finishing. Source cuts are derived from time in seconds, not the number of encoded frames: a few frames are absent at recording breaks. XML structure and links can be checked locally without proving import in an Adobe session.

- [Premiere XML import](https://helpx.adobe.com/premiere-pro/using/importing-xml-project-files-final.html). Use the original media, not the 540p browser references or flattened reels.
- Triage first. Level visibly crooked shots with a small **Motion → Rotation** adjustment, keyframing if needed, and crop only enough to fill the frame. Preserve deliberate motorcycle lean. Use [Warp Stabilizer](https://helpx.adobe.com/premiere-pro/using/stabilize-motion-warp-stabilizer-effect.html) selectively; stabilizing shake is not horizon lock. No gyro stream has been identified. [Gyroflow](https://github.com/gyroflow/gyroflow) is a better fit with usable synchronized gyro data and a lens profile.
- Match exposure and white balance separately for daylight, rain, dusk and night in Lumetri. Monitor clipped highlights and noise. Start with a clean 1080p master. Test upscaling a short, difficult shot before processing a whole project. Resolve Studio's [Super Scale](https://www.blackmagicdesign.com/products/davinciresolve/studio) is an option, not a way to recover detail absent from the original.
- Listen to a sample after removing DC/low rumble, before boosting gain. Recorded sound may be predominantly noise. Use a separate bed of licensed or original music and usable ride ambience; do not replace engine sound with speech enhancement. No music or additional effects are embedded in the rough cut.
- For recurring manual actions, consider an [Adobe UXP panel](https://developer.adobe.com/premiere-pro/uxp/) and a narrow local bridge. MCP is a control channel, not an editing engine. The [third-party Premiere MCP project](https://github.com/hetpatel-11/Adobe_Premiere_Pro_MCP) describes a CEP bridge with configuration changes. No panel, server or debug mode was installed or enabled for this handoff. Test on a copy before allowing any project writes.

## Accounting

`measure_job.py runtime/meter-<stage>.json <executable> <args...>` runs a child in its own Windows accounting job. Use a different filename per stage, and archive old meter files outside that glob before a new experiment. CPU is cumulative kernel plus user time including child processes; the sampler overhead is included. `usage_report.py` inventories logical file sizes and merges overlapping stage intervals into one wall duration. The Windows GPU Engine Running Time counters are sampled about once per second for job PIDs only. These are approximate engine-seconds, not exclusive time, GPU power, system utilization or a benchmark. Video decode, 3D/DirectML, Vulkan compute and copy work can overlap. Unrelated applications are excluded. The day-render caches in `renders/` are not required to watch the HTML. The continuous `road-*.mp4` references and `thumbs/` are required. Do not delete any files without checking which other tools use them.
