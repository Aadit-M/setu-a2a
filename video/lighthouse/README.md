# Project Lighthouse explainer video

A narrated explainer video, about 4 minutes at 1920x1080 and 30 fps, covering **Project Lighthouse on Setu**. Everything that builds it lives in this folder. None of Setu's application code, schema or tests is touched.

| File | What it is |
|---|---|
| `capture_screenshots.py` | Playwright script. It reseeds Project Lighthouse, plays all 8 scenes live in 4 isolated browser sessions (1440x900 @ 2x) and writes `assets/screenshots/*.png` plus `assets/capture-facts.json`. |
| `narration.json` | The single source for the voiceover text, the on-screen notes for each scene and the pronunciation overrides. |
| `generate_voiceover.py` | Turns `narration.json` into `assets/audio/*.mp3`, sentence-timed captions (`assets/audio/manifest.json`) and `script.md`. |
| `script.md` | The storyboard and script (generated, so edit `narration.json` instead). |
| `src/` | The Remotion composition (React + TypeScript). |
| `out/project-lighthouse-explainer.mp4` | The rendered video. It is not committed. |

## Rebuild from scratch

The demo stack must be running first. Run this from the repo root:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\lighthouse-demo.ps1
```

1. Capture the screenshots. This reseeds the Lighthouse rooms, then plays the story. Playwright's Chromium is used if it is installed, otherwise Edge or Chrome.
   ```powershell
   server\.venv\Scripts\python.exe video\lighthouse\capture_screenshots.py
   ```
2. Generate the voiceover. It uses ElevenLabs with the Brian voice, model `eleven_turbo_v2_5` and speed 1.1, all set in `narration.json` under `elevenlabs`. Put `ELEVENLABS_API_KEY=...` in the repo's `.env`. The key is never printed.
   ```powershell
   cd video\lighthouse
   python -m venv .venv; .venv\Scripts\python.exe -m pip install edge-tts
   .venv\Scripts\python.exe generate_voiceover.py
   ```
   - Captions use ElevenLabs' character timestamps. The timestamps are also saved as `assets/audio/*.alignment.json`.
   - Scenes whose text and voice settings haven't changed are skipped, so reruns spend no credits. Pass `--force` to regenerate everything.
   - Pass `--only s3` to regenerate one scene.
   - Pass `--voice <elevenlabs-voice-id>` to change the voice.
   - Pass `--engine edge` for free Edge TTS with no key.
   - Pass `--silent` for offline, silent tracks timed at about 155 wpm.
   - To use **your own recording**, save it as `assets/audio/custom/<scene-id>.mp3` and rerun. That scene's length and captions then follow your file.
3. Render and check the output.
   ```powershell
   npm install
   npm run render
   ffprobe -v error -show_entries stream=codec_type,codec_name -of csv=p=0 out\project-lighthouse-explainer.mp4
   ```
   `npm run studio` opens the Remotion Studio for scrubbing and tweaking.

Callout boxes are defined in `src/shots.ts` as pixel rectangles on the screenshots. Each one appears at the narration word named in its `at` field. If a recapture changes the page layout, adjust the rectangles there.

The capture script never prints `.env` values. The admin credentials go only into the seeder's environment, and the seeder's output is discarded.
