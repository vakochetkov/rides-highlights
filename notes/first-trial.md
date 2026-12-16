https://github.com/mifi/lossless-cut

Hours to short
- https://github.com/pawkor/ai-autoedit
- https://github.com/tiwu/dive-clip-tui
- https://github.com/liambarrett26/butterfly
- https://github.com/ianmacomber/ride-recap
- https://github.com/TKMT-ish/ride-storyteller
- https://github.com/sandovalchristian033/gopro-highlight-pipeline
- https://github.com/aminkevich/mpv-camera-triage
- https://github.com/tn8or/videobrowser
- https://github.com/line/lighthouse
- https://github.com/laypauls/velio-mam-desktop

## ADV helmet cam — local highlight trial · 2026-12-16

Historical record of the first trial. The project moved under `B_ContentArchive` after this. Use the [current run instructions](../README.md), not the original dated commands below. [Review the original 18](../trial/Review.html).

Goal: turn a full day into 10–15 minutes (or less) with control over the selections. Priorities: unexpected road traffic interactions, a sense of speed and bends, views, intentional stops, nature, dirt/gravel. Commentary is optional. Keep the original audio and editable source ranges; finish music and editing separately.

### How to review

1. Open `D:\External\RideHighlights\trial\Review.html` in Edge or Chrome. Use **K** keep, **X** reject, **N** next. Optional: pause and use **I/O** to trim a preview. Export the kept CSV before closing; browser storage is not a backup.
2. In LosslessCut, open **the original MP4** below, not the 480p reel. Import the CSV as seconds-based segments. You can lengthen the handles there. Stream-copy cuts can move to keyframes.
3. Record which suggestions were worth keeping and a few known misses. Labels describe **what the search looked for**, not verified events. A static image doesn't establish an overtake or speed. No picks before 01:23:00 does not mean nothing happened then.

Source: `D:\External\B_ContentArchive\novatek\Movie\20260731_140519_210825.h265.mp4` (9.13 GB, 04:43:50.233, HEVC 1080p ~30 fps, mono AAC). FFprobe showed no separate telemetry stream. Check for a separate GPX/FIT track before attempting actual speed detection. The original stayed untouched.

### What we measured

- [Dive Clip v0.36.0](https://github.com/tiwu/dive-clip-tui/tree/97f60a18ccd0ed6a605f053c5f3bf63a6e059509): ran its `screen_clip` pre-screen on four ~1 min samples near 00:10, 01:30, 03:20 and 04:35. **32/32 windows passed** in ~7 s. It filters unusable footage, not ordinary riding. No Ollama service or paid provider was used. This was **not** a run of Dive Clip's AI scan.
- For actual selection, local FFmpeg decoded 4,258 keyframes from the entire file. [CLIP ViT-B/32 ONNX](https://huggingface.co/Xenova/clip-vit-base-patch32) indexed them in **160.44 seconds**, using ONNX Runtime DirectML on the RX 6700 XT with CPU fallback. This excludes setup, rendering and review. The model uses a square center crop, which can miss events at the edges. Source timestamps came from the decoded frames, not frame number × 4.
- Text prompts plus nearby-frame scores, a similarity penalty and 70 s minimum spacing produced **three proposals per group**: Traffic, Dirt, Stop, Views, Bends, Nature. Each has six seconds before and after its anchor. Fixed quotas force some weak picks. Dive Clip's technical pre-screen then passed **18/18** 12 s proxies at 2 fps. Verified the 18 A/V previews and CSV times. No quality labels from a human yet.
- **Verdict:** local first-pass indexing is practical. The main question is quality, especially traffic. Keyframes were ~4 s apart, so brief events can disappear between samples. Next: compare against known events, run a denser pass on 10–20 minutes including misses, and compare 4–8 ordered frames per candidate with short video snippets. Keep stops where riders or scenery make them interesting; do not blanket-filter stationary shots.

### Why these tools

| Tool | Decision |
|---|---|
| Dive Clip | Best next test for custom motorcycle prompts. Native Ollama/OpenRouter. Default prompts penalize stationary shots. Its frame scan is not continuous video reasoning. |
| AI-autoedit | Closest UI/visual workflow. CUDA/NVENC still hardcoded in parts of the scan. Change the negatives for stops and traffic before testing. |
| Butterfly | Alternative offline baseline with `--preset bike --dry-run`. Windows CPU path untested by author. |
| Ride Recap | Revisit with FIT data; bicycle metrics and 10 s coarse spacing make it less useful here. |
| VideoBrowser / LeanCut | Race footage filters cars as paddock activity / speech-led editor. Neither is a good default for these rides. |

### Models, privacy and costs

All footage processing in this trial was local. **$0 in external inference charges.** Pi's `openai-codex` subscription is a login for supported agent workflows, not a general API key to put into Dive Clip. If sharing frames is acceptable, try a few timestamped contact sheets in an image-capable Pi/Codex session first. This uses plan quota and sends those images to the provider. No need to expose or copy OAuth credentials. Dedicated automation can use a separate [OpenAI vision API](https://developers.openai.com/api/docs/guides/images-vision/) key via an adapter or [OpenRouter](https://openrouter.ai/models) through Dive Clip. For actual video rather than stills, consider [Gemini video understanding](https://ai.google.dev/gemini-api/docs/video-understanding) on shortlisted excerpts only. Measure actual usage on a small batch before a day run. [Codex authentication](https://developers.openai.com/codex/auth/).

### Local files and reruns

Workspace: `D:\External\RideHighlights`. Trial scripts target this one source. Keep `trial/index.npz` for new searches without re-decoding. To rerank, first export review choices and back up `trial` if needed. Adjust `QUERIES` in `shortlist.py`. Run in PowerShell:

```powershell
cd D:\External\RideHighlights
# Only if the source/index changes: .\.vision\Scripts\python.exe index_ride.py
.\.vision\Scripts\python.exe shortlist.py
.\.venv\Scripts\python.exe -X utf8 review.py
```

Logs: `trial/index.log`, `trial/t*.json` (sample pre-screens), `trial/dive_trace.json` (preview gates), `trial/picks.json` (anchors and ranges). Separate environments: `.vision` for DirectML and `.venv` for Dive Clip pre-screen dependencies. Not a full TUI install.

### Notes after watching

- Keepers: __ / 18
- False positives / labels to change:
- Known missed moments (source time + description):
- Next comparison: denser traffic scan vs. multi-frame reviewer.