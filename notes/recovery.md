# Missed moments · source review, not a replacement edit

## Why the previous selection failed

The fast selector and deep review both budgeted relatively few seconds per event. A parked viewpoint and looking down at the tank were treated as visual defects even when the subject was a stop. In the June 17 deep results the first forecourt was an extended-only `Stop` around 01:10:32; the second was a shortlisted arrival ending about 02:00:41. Neither told the story at the pumps. An evening stretch also competed for the same visual diversity budget as daytime footage. The original acceleration detector deliberately required a low of 40 km/h or less and a sustained 90+ km/h; it ignored many rolling increases.

The local timestamp audit examined 47 archived GPX files plus one untimed downloaded route. No timestamps covered June 17 or 18 at UTC+3. The untimed track did not approach Ryazan. A route without timestamps cannot establish acceleration or align a particular turn. Filename dates are not reliable evidence by themselves. To revisit this, supply the original location log or a GPX containing actual timed trackpoints, not a directions export. Do not shift the June 19 track to cover June 17.

## New evidence

- `recovery_motion.py` reads the existing continuous source proxies, not the assembled reels. A separate central horizon region at 6 Hz measures horizontal image motion; wider optical expansion uses a road crop. `recovery_scan.py` checks for sustained movement, landscape/sky cues and multi-second curvature. A moving helmet, approaching vehicle or changing scenery can mimic acceleration. It does not yield km/h. The evening search band is specific to this ride.
- A forecourt search looks for neighboring evidence of canopy, pump and tank independently of the normal riding-quality gates. Unconfirmed suggestions stay in Extended. The June 17 shortlist also includes locally inspected stop, departure, evening and bend ranges. The pump search itself also produced leads at approximately 01:10:53, 02:01:59 and 02:06:07, but these were checked on the same ride, not a blind validation. The June 18 service bay is not called a fuel stop.
- `route_signals.py` uses the provisional **June 19–21** pairing only. It works inside each original uninterrupted camera/GPX intersection. Bearings over 50 m baselines every 25 m capture long bends and linked direction changes over 300, 500 and 800 m. It separates increasing pace from a low-speed pull. Endpoints require adjacent supporting measurements. Coarse elevation profiles use five medians with outlier, continuity and reversal guards; they indicate possible views, not verified climbs or precise gradients. A visual scenery score influences priority, not GPS validity. GPX estimates can still be wrong.
- `recovery_review.py` excludes time already in the deep shortlist and checks camera continuity. The new-picks and extended CSVs contain non-overlapping cuts. The earlier shortlist remains a separate filter, and the original two review pages and vote namespaces are unchanged. Context and alternative choices can revisit old footage. Local `recovery/<day>/edit.json` arrays of `[start,end,method,title,note]` reflect editorial inspection; they are not model wins and are not checked in. Without them the automated results differ.

## Snapshot and finishing choices

The local supplement contains 32 / 8 / 15 / 15 / 15 new picks in June 17–21 order, 85 total (47:41.55), or 170 including the extended pool. These are review candidates, not a finished edit or a measured precision improvement. The 37-tile June 17–18 optical job ran from about 14:12:04 to 14:19:56 (7:52 wall); an interim Windows process snapshot reported 307.28 CPU seconds for its Python worker alone. No full job-object or GPU counter log was captured, so this is a lower bound rather than a total. `recovery/` uses about 4.43 MB logical space by referencing already existing review videos.

Try [Resolve Free](https://www.blackmagicdesign.com/products/davinciresolve/edit) with the original-linked XML first. Check levels with scopes: `ffprobe` reports 8-bit full-range 4:2:0 Main HEVC, BT.709 for June 17–18. [Resolve 21.1 codecs, Windows p.9](https://documents.blackmagicdesign.com/SupportNotes/DaVinci_Resolve_21_Supported_Codec_List.pdf) lists OS-supported H.265 profiles and additional profiles/GPU acceleration in Studio. Check import, smooth playback, levels and linked audio before deciding whether to use proxies. If the original will not decode, a mezzanine transcode may be necessary rather than simply generating proxies inside Resolve. Use gentle translation stabilization first, limited rotation keyframes for unwanted drift, and retain intentional lean. Try native HD before paying for [Studio](https://www.blackmagicdesign.com/products/davinciresolve/studio) for Super Scale, noise reduction or official external scripting. The [third-party MCP project](https://github.com/samuelgursky/davinci-resolve-mcp) notes version-dependent restrictions on Free. No extension, editor or bridge is required to write the XML. [Kdenlive](https://kdenlive.org/) is a free alternative; its [MLT-based project format](https://docs.kdenlive.org/en/project_and_asset_management/file_management/project_files.html) differs from FCP 7 XML. Do not assume a direct import. [Shotcut](https://www.shotcut.org/features/) offers a simpler edit and sound workflow.

## Review and export

`recovery/Review.html` includes June 17–21 tabs, thumbnails, bounded context, comparison, individual votes, trims and per-day CSVs. Keep the existing `approach/` and `trip/` trees alongside it. `recovery/<day>/Resolve.xml` is a **Final Cut Pro 7 interchange timeline** of that day's supplemental shortlist referencing the original MP4. It is not a native Resolve project. Import one file via File → Import → Timeline, relink original media if necessary, and check sync at several cuts. The files use 30 fps source time and linked mono audio, not a proxy or flattened reel. XML/CSV structure is checked locally; import in Resolve is not verified. Original-day `Premiere.xml` files use the same interchange format. For custom kept CSVs use the existing `premiere.py DAY --csv <dated-kept-file>` exporter; no Adobe installation is required. Avoid overwriting existing custom timelines.

On the configured machine run these from the repository root after both original June batches exist:

```powershell
$py = '.\.vision\Scripts\python.exe'
& $py recovery_motion.py
& $py recovery_scan.py 20260617 20260618 20260619 20260620 20260621
& $py recovery_review.py
& $py -m unittest discover -s tests
```

The earlier reviews' `--page-only` rebuild can add navigation links to this supplement without changing their selections. Camera footage, route data, computed arrays, XML, HTML and votes stay local.
