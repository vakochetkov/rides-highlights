# Action, continuity and sound review

`action/Review.html` is a separate chronological revision of the [diary](diary.md). **★ Changes only** is a playback filter, not a different CSV. The default includes all earlier main selections; a revised range must contain the previous interval. **Kept CSV** merges currently kept times for the active recording. Backup and restore are separate from the earlier diary. Neither old votes nor manual cues are auto-kept.

| June | Current diary | New or revised |
|---|---:|---:|
| 17 | 109 | 15 |
| 18 | 53 | 0 |
| 19 | 99 | 2 |
| 20 | 52 | 0 |
| 21 | 100 | 4 |

- **Traffic:** the earlier detector did find candidate passes that were buried below the shortlist. A second search used CLIP, cached optical signals and earlier track leads away from selected intervals, running YOLOX on 157 neighborhoods of 17 seconds at 5 fps. The tracker checks growth and travel toward either edge plus vehicles on both sides. There were 52 candidate windows for inspection, not 52 proven overtakes. The 15 new June 17 sequences were chosen after visual inspection. Some join multiple maneuvers. Neither direction, clearance nor physical speed can be inferred from a single box; oncoming vehicles and parked cars are common false positives. There is no timed GPX for this day.
- **Continuity:** an isolated acceleration can suppress an overlapping turn, and a forecourt arrival can end before the pump. The revision preserves approach, action and exit together where supported. The manual audit measures exact point containment, nearest signed boundary offsets and union duration for intervals. Unmarked footage is not a negative. The revised example is informed by feedback and is not a held-out score. The personal marks and results remain local.
- **Coverage:** for the June 19 Murom question, the visible clock on the final original frame and the last two daily source manifests agree that recording ended before either bridge crossing. File numbering proceeds consecutively into the next day. No corresponding second video was identified in the local Novatek, GoPro or Media directories by date. GPS continues where video does not; that cannot explain why the camera stopped. The older gravel label just before the end showed pavement. A slower out-and-back leg after the camera stopped is plausible, but track geometry cannot prove road surface. A targeted visual search of the earlier road is not exhaustive.
- **Sound:** `action/Sound.html` contains nine detected groups and five known visual reference clips. Start quietly. Both originals have a substantial DC bias and steady tones. The scanner decodes to mono 16 kHz, removes the mean per 250 ms and measures Hann-windowed band power. It requires concurrent activity over −68 dBFS in 350–850 Hz and −65 dBFS in 850–1850 Hz. Hits no more than six seconds apart are grouped. June 17 had no such bursts, June 21 had nine clusters. This is a conservative transient test, not a silence, speech, or engine detector. Handling/connector noise can dominate; the marked acceleration did not stand out. Listening copies apply a high-pass, 2 kHz notch, low-pass, gain and peak limiter. Do not amplify the full recording blindly. No music, speech reconstruction or generated effects were mixed in.

## Configured-machine commands

Run from the project root after the [diary](diary.md) has been built. Replace the example marks path with the local export. These experiments reuse June-specific caches; keep them with the original sources. Do not mix recalculated leads with old caches when changing detection settings.

```powershell
$py = '.\.vision\Scripts\python.exe'
& $py mark_audit.py "$HOME\Downloads\20260621-my-moments.json"
& $py action_scan.py 20260617
& $py action_tracks.py 20260617
& $py sound_scan.py 20260617 20260621
& $py sound_review.py
& $py action_review.py
& $py -m unittest discover -s tests
```

`action/<day>/ranges.json` contains optional, locally inspected `[start,end,title,note]` ranges. Without them the revision reproduces the earlier main diary, not the editorial corrections. Rendered files, GPS, votes, case data and local ranges are not published. The review also needs its earlier `story`, `trip`, `approach` and `recovery` folders.

`route_check.py DAY LAT LON RADIUS_METRES` compares actual fixes near a public landmark against estimated camera spans, without transmitting coordinates. For a bridge compare [published coordinates](https://en.wikipedia.org/wiki/Murom_Bridge) against more than one point on the structure. A proximity radius is not the bridge deck. Check the final burned-in clock, neighboring source numbers and original footage independently before attributing a selection failure.

The metered traffic scan took 778 s, two-day sound analysis 481 s (overlapping), and listening renders 36 s. Combined active wall time about 13:34, CPU core-time about 8:48, sampled GPU 3D about 82 s. These totals do not include manual inspection or development. The `action` tree adds about 91 MB. Checks included 44 automated tests, simulated browser controls, all earlier main intervals retained, CSV/linked XML timing and decoded listening-copy peaks. No editor import or human judgment of audio intelligibility is implied.
