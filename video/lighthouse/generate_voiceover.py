"""Generate the narration track, caption timings and script.md from narration.json.

    video/lighthouse/.venv/Scripts/python.exe video/lighthouse/generate_voiceover.py
    ... generate_voiceover.py --only s3              # regenerate one scene
    ... generate_voiceover.py --force                # regenerate even if text/voice unchanged
    ... generate_voiceover.py --engine edge          # free Edge TTS instead of ElevenLabs
    ... generate_voiceover.py --silent               # offline: silent tracks timed at ~155 wpm

Engines (narration.json "engine"):
  elevenlabs  ElevenLabs text-to-speech with character timestamps (voice, model and settings in
              narration.json "elevenlabs"). Reads ELEVENLABS_API_KEY from the environment or the
              repo's .env; the key is never printed. Scenes whose text and voice settings are
              unchanged are skipped, so reruns do not spend credits.
  edge        Edge TTS (no key).

To use your own recording instead, drop an MP3 at assets/audio/custom/<scene-id>.mp3 and rerun:
it is used as-is and the scene's length and captions follow it. Remotion reads
assets/audio/manifest.json, so re-render after this.
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import hashlib
import json
import os
import re
import shutil
import subprocess
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
AUDIO = HERE / "assets" / "audio"
CUSTOM = AUDIO / "custom"
NARRATION = HERE / "narration.json"
TICKS = 10_000_000  # edge-tts offsets are in 100 ns units
MAX_CAPTION = 84
ELEVEN_URL = "https://api.elevenlabs.io/v1/text-to-speech/{voice}/with-timestamps?output_format=mp3_44100_128"


def spoken(text: str, say: dict[str, str]) -> str:
    for k in sorted(say, key=len, reverse=True):
        text = re.sub(rf"(?<![\w.]){re.escape(k)}(?![\w])", say[k], text)
    return text


SENTENCE = r"(?<=[.!?])\s+(?=[A-Z0-9])"


def sentences(text: str) -> list[str]:
    return [s for s in re.split(SENTENCE, text.strip()) if s]


def sentence_offsets(text: str) -> list[int]:
    """Character index where each sentence of `text` starts."""
    t = text.strip()
    return [0] + [m.end() for m in re.finditer(SENTENCE, t)]


def chunk(sentence: str) -> list[str]:
    """Split a long sentence into caption-sized pieces at punctuation, then at spaces."""
    if len(sentence) <= MAX_CAPTION:
        return [sentence]
    parts = re.split(r"(?<=[,:;])\s+", sentence)
    out: list[str] = []
    cur = ""
    for p in parts:
        if cur and len(cur) + 1 + len(p) > MAX_CAPTION:
            out.append(cur)
            cur = p
        else:
            cur = f"{cur} {p}".strip()
    out.append(cur)
    final: list[str] = []
    for piece in out:
        while len(piece) > MAX_CAPTION:
            cut = piece.rfind(" ", 0, MAX_CAPTION)
            final.append(piece[:cut])
            piece = piece[cut + 1 :]
        final.append(piece)
    return final


def probe_duration(path: Path) -> float:
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
        capture_output=True,
        text=True,
        check=True,
    )
    return float(r.stdout.strip())


# ---------------------------------------------------------------- engines


async def edge_tts_scene(text: str, voice: str, rate: str, out: Path) -> list[float]:
    import edge_tts

    try:
        com = edge_tts.Communicate(text, voice, rate=rate, boundary="SentenceBoundary")
    except TypeError:  # older edge-tts
        com = edge_tts.Communicate(text, voice, rate=rate)
    starts: list[float] = []
    with out.open("wb") as f:
        async for c in com.stream():
            if c["type"] == "audio":
                f.write(c["data"])
            elif c["type"] == "SentenceBoundary":
                starts.append(c["offset"] / TICKS)
    return starts


def eleven_key() -> str:
    key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    env = ROOT / ".env"
    if not key and env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            if line.strip().startswith("ELEVENLABS_API_KEY="):
                key = line.split("=", 1)[1].strip().strip("\"'")
    if not key:
        raise SystemExit(
            "ELEVENLABS_API_KEY is not set. Add it to the repo's .env (ELEVENLABS_API_KEY=...) "
            "or the environment, or run with --engine edge."
        )
    return key


def elevenlabs_scene(text: str, cfg: dict, out: Path, prev_text: str, next_text: str) -> list[float]:
    body = {
        "text": text,
        "model_id": cfg["model_id"],
        "voice_settings": cfg.get("voice_settings", {}),
        # Neighbouring scenes keep the delivery continuous across clips.
        "previous_text": prev_text or None,
        "next_text": next_text or None,
    }
    req = urllib.request.Request(
        ELEVEN_URL.format(voice=cfg["voice_id"]),
        data=json.dumps(body).encode(),
        headers={"xi-api-key": eleven_key(), "Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            data = json.loads(r.read())
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")[:400]
        raise SystemExit(f"ElevenLabs returned HTTP {e.code}: {detail}") from None
    out.write_bytes(base64.b64decode(data["audio_base64"]))
    # Keep the timestamps next to the audio so caption timing can be rebuilt without new credits.
    align = data.get("alignment") or data.get("normalized_alignment") or {}
    out.with_suffix(".alignment.json").write_text(json.dumps(align), encoding="utf-8")
    return starts_from_alignment(text, align)


def starts_from_alignment(text: str, align: dict) -> list[float]:
    """Start time of each sentence of `text`, located in the aligned characters."""
    chars = align.get("characters") or []
    times = align.get("character_start_times_seconds") or []
    joined = "".join(chars)
    if not joined or len(times) != len(chars):
        return []
    starts, pos = [], 0
    for off in sentence_offsets(text):
        probe = text.strip()[off : off + 14]
        i = joined.find(probe, pos)
        if i < 0:
            return []
        starts.append(float(times[i]))
        pos = i + 1
    return starts


def silent(seconds: float, out: Path) -> None:
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono",
         "-t", f"{seconds:.2f}", "-q:a", "9", str(out)],
        check=True,
    )


# ---------------------------------------------------------------- captions + script


def cues_for(text: str, duration: float, starts: list[float]) -> list[dict]:
    sents = sentences(text)
    if len(starts) != len(sents):  # no usable boundaries: share time by length
        total = sum(len(s) for s in sents)
        t, starts = 0.0, []
        for s in sents:
            starts.append(t)
            t += duration * len(s) / total
    cues = []
    for i, s in enumerate(sents):
        a = starts[i]
        b = starts[i + 1] if i + 1 < len(sents) else duration
        pieces = chunk(s)
        n = sum(len(p) for p in pieces)
        t = a
        for p in pieces:
            d = (b - a) * len(p) / n
            cues.append({"start": round(t, 3), "end": round(t + d, 3), "text": p})
            t += d
    return cues


def write_script_md(doc: dict, manifest: dict) -> None:
    lines = [
        "# Project Lighthouse on Setu: explainer script and storyboard",
        "",
        "_An information barrier that sees derived leaks: the story of a secret that nobody copied._",
        "",
        "Generated from `narration.json` by `generate_voiceover.py`; edit the JSON, not this file.",
        f"Voice: {manifest['voice']} · total narration {manifest['total']:.0f}s "
        f"(video adds ~{manifest['padding']:.1f}s per scene for transitions).",
        "",
    ]
    t = 0.0
    chapter = None
    for s, m in zip(doc["scenes"], manifest["scenes"]):
        if s["chapter"] != chapter:
            chapter = s["chapter"]
            lines += [f"## {chapter}", ""]
        dur = m["duration"] + manifest["padding"]
        mm = lambda x: f"{int(x // 60)}:{int(x % 60):02d}"  # noqa: E731
        lines += [
            f"### `{s['id']}` ({mm(t)}–{mm(t + dur)})",
            "",
            f"**On screen:** {s['visual']}",
            "",
            f"> {s['text']}",
            "",
        ]
        t += dur
    lines += [f"**Running time:** about {int(t // 60)}:{int(t % 60):02d}.", ""]
    (HERE / "script.md").write_text("\n".join(lines), encoding="utf-8")


# ---------------------------------------------------------------- main


async def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", help="regenerate a single scene id")
    ap.add_argument("--engine", choices=["elevenlabs", "edge"])
    ap.add_argument("--force", action="store_true", help="regenerate even if unchanged")
    ap.add_argument("--silent", action="store_true", help="silent timed tracks (offline)")
    ap.add_argument("--voice", help="Edge TTS voice name, or ElevenLabs voice id")
    args = ap.parse_args()

    doc = json.loads(NARRATION.read_text(encoding="utf-8"))
    engine = "silent" if args.silent else (args.engine or doc.get("engine", "edge"))
    eleven = dict(doc.get("elevenlabs", {}))
    if engine == "elevenlabs":
        if args.voice:
            eleven["voice_id"], eleven["voice_name"] = args.voice, args.voice
        say = eleven.get("say", {})
        voice_label = f"ElevenLabs {eleven.get('voice_name', eleven['voice_id'])} ({eleven['model_id']})"
        settings = {k: eleven[k] for k in ("voice_id", "model_id", "voice_settings")}
    else:
        voice = args.voice or doc["voice"]
        say = doc.get("say", {})
        voice_label = f"Edge TTS {voice}"
        settings = {"voice": voice, "rate": doc.get("rate", "+0%")}

    AUDIO.mkdir(parents=True, exist_ok=True)
    CUSTOM.mkdir(parents=True, exist_ok=True)
    manifest_path = AUDIO / "manifest.json"
    old = {}
    if manifest_path.exists():
        old = {m["id"]: m for m in json.loads(manifest_path.read_text(encoding="utf-8"))["scenes"]}

    spoken_all = [spoken(s["text"], say) for s in doc["scenes"]]
    scenes = []
    for i, s in enumerate(doc["scenes"]):
        out = AUDIO / f"{s['id']}.mp3"
        custom = CUSTOM / f"{s['id']}.mp3"
        key = hashlib.sha256(json.dumps([engine, settings, spoken_all[i]], sort_keys=True).encode()).hexdigest()[:16]
        prior = old.get(s["id"])
        skip = (args.only and s["id"] != args.only) or (
            not args.force and prior is not None and prior.get("key") == key and not custom.exists()
        )
        if skip and prior is not None and out.exists():
            scenes.append({**prior, "chapter": s["chapter"]})
            continue
        starts: list[float] = []
        if custom.exists():
            shutil.copyfile(custom, out)
            source = "custom"
        elif engine == "silent":
            silent(len(s["text"].split()) / 2.6, out)
            source = "silent"
        elif engine == "elevenlabs":
            prev_t = spoken_all[i - 1] if i > 0 else ""
            next_t = spoken_all[i + 1] if i + 1 < len(spoken_all) else ""
            starts = await asyncio.to_thread(elevenlabs_scene, spoken_all[i], eleven, out, prev_t, next_t)
            source = "elevenlabs"
        else:
            starts = await edge_tts_scene(spoken_all[i], settings["voice"], settings["rate"], out)
            source = "edge-tts"
        dur = probe_duration(out)
        scenes.append({
            "id": s["id"],
            "chapter": s["chapter"],
            "audio": f"audio/{s['id']}.mp3",
            "duration": round(dur, 3),
            "source": source,
            "key": key,
            "cues": cues_for(s["text"], dur, starts),
        })
        print(f"{s['id']:<13} {dur:6.2f}s  {source}{'' if starts else '  (captions timed by length)'}")

    manifest = {
        "voice": voice_label,
        "padding": 1.2,
        "total": round(sum(x["duration"] for x in scenes), 2),
        "scenes": scenes,
    }
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    write_script_md(doc, manifest)
    print(f"total narration {manifest['total']:.1f}s -> {manifest_path.relative_to(HERE)}")


if __name__ == "__main__":
    asyncio.run(main())
