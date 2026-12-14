import manifestJson from "../assets/audio/manifest.json";

export const FPS = 30;
export const W = 1920;
export const H = 1080;

export const C = {
  navy: "#0f172a",
  navy2: "#16213a",
  navy3: "#1e2b47",
  line: "#2c3b5c",
  amber: "#f59e0b",
  amberSoft: "rgba(245, 158, 11, 0.16)",
  paper: "#f8f6f1",
  muted: "#94a3b8",
  dim: "#64748b",
  red: "#f87171",
  green: "#4ade80",
  private: "#fb7185",
  public: "#38bdf8",
  oversight: "#c084fc",
  auditor: "#4ade80",
};

export const FONT = '"Segoe UI", "Inter", "Helvetica Neue", Arial, sans-serif';
export const MONO = '"Cascadia Code", "Consolas", "SFMono-Regular", monospace';

export type Cue = { start: number; end: number; text: string };
export type SceneAudio = {
  id: string;
  chapter: string;
  audio: string;
  duration: number;
  source: string;
  cues: Cue[];
};
type Manifest = { voice: string; padding: number; total: number; scenes: SceneAudio[] };

export const manifest = manifestJson as Manifest;

/** Narration starts this long into each scene; the rest of the padding is the tail. */
export const LEAD = 0.45;

export const sceneFrames = (s: SceneAudio) => Math.ceil((s.duration + manifest.padding) * FPS);

export const audioFor = (id: string): SceneAudio => {
  const s = manifest.scenes.find((x) => x.id === id);
  if (!s) throw new Error(`no narration for scene ${id}; run generate_voiceover.py`);
  return s;
};

/** Seconds (scene-relative, including LEAD) at which the narration reaches `needle`. */
export const cueAt = (id: string, needle: string, fallback = 0): number => {
  const s = audioFor(id);
  for (const c of s.cues) {
    const i = c.text.toLowerCase().indexOf(needle.toLowerCase());
    if (i >= 0) return LEAD + c.start + (c.end - c.start) * (i / Math.max(c.text.length, 1));
  }
  return fallback;
};
