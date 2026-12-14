import React from "react";
import { AbsoluteFill, Img, interpolate, Sequence, staticFile, useCurrentFrame } from "remotion";
import { Avatar, ChapterTag, ease, PEOPLE, usePop } from "../components";
import { Callout, Shot, ShotSceneDef } from "../shots";
import { C, cueAt, FONT, FPS } from "../theme";

// The screenshot card: 16:10 like the 1440x900 captures.
const CARD = { left: 56, top: 92, w: 1392, h: 870 };
const PANEL = { left: 1484, w: 380 };

type Timed = Callout & { t: number; n: number; shot: number };

/** When each callout appears: at the narration word it names, else spread through its shot. */
function timeCallouts(def: ShotSceneDef, ranges: [number, number][]): Timed[] {
  const out: Timed[] = [];
  let n = 1;
  def.shots.forEach((shot, si) => {
    const [a, b] = ranges[si];
    shot.callouts.forEach((c, ci) => {
      const spread = a + 0.6 + ((b - a - 1.2) * ci) / Math.max(shot.callouts.length, 1);
      let t = c.at ? cueAt(def.id, c.at, spread) : spread;
      t = Math.min(Math.max(t, a + 0.35), b - 0.8);
      out.push({ ...c, t, n: n++, shot: si });
    });
  });
  return out;
}

const Box: React.FC<{ c: Timed; scale: number; local: number }> = ({ c, scale, local }) => {
  const p = interpolate(local, [c.t * FPS, c.t * FPS + 10], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: ease });
  if (p <= 0) return null;
  const bw = 4 / scale;
  return (
    <div
      style={{
        position: "absolute",
        left: `${c.box.x * 100}%`,
        top: `${c.box.y * 100}%`,
        width: `${c.box.w * 100}%`,
        height: `${c.box.h * 100}%`,
        border: `${bw}px solid ${C.amber}`,
        borderRadius: 10 / scale,
        background: "rgba(245,158,11,0.07)",
        boxShadow: `0 0 0 ${6 / scale}px rgba(245,158,11,0.18), 0 0 ${28 / scale}px rgba(245,158,11,0.45)`,
        opacity: p,
        transform: `scale(${1.08 - 0.08 * p})`,
      }}
    >
      <div
        style={{
          position: "absolute",
          // Left of the box; to its right when the box is small (a button with a neighbour on the left).
          left: c.box.w < 0.1 ? `calc(100% + ${10 / scale}px)` : -46 / scale,
          top: `calc(50% - ${18 / scale}px)`,
          width: 36 / scale,
          height: 36 / scale,
          borderRadius: 18 / scale,
          background: C.amber,
          color: C.navy,
          fontFamily: FONT,
          fontWeight: 800,
          fontSize: 21 / scale,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          boxShadow: "0 2px 8px rgba(0,0,0,0.35)",
        }}
      >
        {c.n}
      </div>
    </div>
  );
};

const ShotView: React.FC<{ shot: Shot; len: number; callouts: Timed[]; offset: number }> = ({ shot, len, callouts, offset }) => {
  const f = useCurrentFrame(); // relative to this shot's Sequence
  // Camera: start on the whole page, then glide to each callout as it appears, and finally
  // settle on the shot's overview focus. Each move eases over MOVE frames.
  const MOVE = 26;
  type Cam = { x: number; y: number; s: number; at: number };
  const keys: Cam[] = [{ x: 0.5, y: 0.5, s: 1, at: 0 }];
  for (const c of callouts) {
    const fit = Math.min(0.82 / c.box.w, 0.72 / c.box.h);
    keys.push({
      x: c.box.x + c.box.w / 2,
      y: c.box.y + c.box.h / 2,
      s: Math.max(1, Math.min(shot.focus.zoom + 0.15, fit)),
      at: c.t * FPS - offset - 6,
    });
  }
  if (callouts.length > 1) keys.push({ x: shot.focus.x, y: shot.focus.y, s: shot.focus.zoom * 0.9, at: len - MOVE - 14 });
  let cam = keys[0];
  for (let i = 1; i < keys.length; i++) {
    const k = keys[i];
    if (f < k.at) break;
    const p = interpolate(f, [k.at, k.at + MOVE], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: ease });
    cam = { x: cam.x + (k.x - cam.x) * p, y: cam.y + (k.y - cam.y) * p, s: cam.s + (k.s - cam.s) * p, at: k.at };
  }
  const s = cam.s;
  const half = 1 / (2 * s);
  const cx = Math.min(Math.max(cam.x, half), 1 - half);
  const cy = Math.min(Math.max(cam.y, half), 1 - half);
  const tx = CARD.w / 2 - cx * CARD.w * s;
  const ty = CARD.h / 2 - cy * CARD.h * s;
  const fade = interpolate(f, [0, 9, len - 9, len], [0, 1, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <AbsoluteFill style={{ opacity: fade }}>
      <div
        style={{
          position: "absolute",
          left: 0,
          top: 0,
          width: CARD.w,
          height: CARD.h,
          transformOrigin: "0 0",
          transform: `translate(${tx}px, ${ty}px) scale(${s})`,
        }}
      >
        <Img src={staticFile(shot.src)} style={{ width: CARD.w, height: CARD.h, display: "block" }} />
        {callouts.map((c) => (
          <Box key={c.n} c={c} scale={s} local={f + offset} />
        ))}
      </div>
    </AbsoluteFill>
  );
};

export const ShotScene: React.FC<{ def: ShotSceneDef; frames: number; chapter: string }> = ({ def, frames, chapter }) => {
  const f = useCurrentFrame();
  const total = def.shots.reduce((a, s) => a + s.weight, 0);
  // Shot boundaries in frames; the first shot starts at 0, the last ends with the scene.
  const bounds: number[] = [0];
  def.shots.forEach((s) => bounds.push(bounds[bounds.length - 1] + Math.round((frames * s.weight) / total)));
  bounds[bounds.length - 1] = frames;
  const ranges = def.shots.map((_, i) => [bounds[i] / FPS, bounds[i + 1] / FPS] as [number, number]);
  const timed = timeCallouts(def, ranges);
  const person = PEOPLE[def.who];
  const head = usePop(0.15);
  const t = f / FPS;

  return (
    <AbsoluteFill style={{ fontFamily: FONT }}>
      <ChapterTag chapter={chapter} />
      {/* Screenshot card */}
      <div
        style={{
          position: "absolute",
          left: CARD.left,
          top: CARD.top,
          width: CARD.w,
          height: CARD.h,
          borderRadius: 18,
          overflow: "hidden",
          background: C.paper,
          boxShadow: "0 30px 80px rgba(0,0,0,0.55), 0 0 0 1px rgba(255,255,255,0.08)",
        }}
      >
        {def.shots.map((shot, i) => (
          <Sequence key={shot.src} from={bounds[i]} durationInFrames={bounds[i + 1] - bounds[i]} layout="none">
            <ShotView shot={shot} len={bounds[i + 1] - bounds[i]} callouts={timed.filter((c) => c.shot === i)} offset={bounds[i]} />
          </Sequence>
        ))}
      </div>
      <div
        style={{
          position: "absolute",
          left: CARD.left + 18,
          top: CARD.top + CARD.h - 52,
          padding: "6px 14px",
          borderRadius: 8,
          background: "rgba(15,23,42,0.82)",
          color: C.paper,
          fontSize: 18,
          letterSpacing: 0.5,
        }}
      >
        ● Live capture · Setu web app · {person.name}
      </div>

      {/* Side panel */}
      <div style={{ position: "absolute", left: PANEL.left, top: CARD.top, width: PANEL.w, color: C.paper }}>
        <div style={{ opacity: head, transform: `translateY(${(1 - head) * 20}px)` }}>
          <div style={{ color: C.amber, fontSize: 22, fontWeight: 700, letterSpacing: 3, textTransform: "uppercase" }}>
            Scene {def.number} of 8
          </div>
          <div style={{ fontSize: 36, fontWeight: 700, lineHeight: 1.15, marginTop: 10 }}>{def.title}</div>
          <div style={{ display: "flex", alignItems: "center", gap: 14, marginTop: 24 }}>
            <Avatar who={def.who} size={58} />
            <div>
              <div style={{ fontSize: 24, fontWeight: 600 }}>{person.name}</div>
              <div style={{ fontSize: 19, color: person.color }}>
                {person.dept} · {person.side}
              </div>
            </div>
          </div>
          <div style={{ marginTop: 14, fontSize: 18, color: C.muted }}>{def.window}</div>
        </div>
        <div style={{ marginTop: 30, display: "flex", flexDirection: "column", gap: 14 }}>
          {timed.map((c) => {
            const p = interpolate(t, [c.t, c.t + 0.4], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
            const active = t >= c.t && (timed.find((d) => d.n === c.n + 1)?.t ?? Infinity) > t;
            return (
              <div
                key={c.n}
                style={{
                  display: "flex",
                  gap: 14,
                  alignItems: "flex-start",
                  opacity: p * (active ? 1 : 0.62),
                  transform: `translateX(${(1 - p) * 24}px)`,
                }}
              >
                <div
                  style={{
                    width: 34,
                    height: 34,
                    borderRadius: 17,
                    flexShrink: 0,
                    background: active ? C.amber : "transparent",
                    border: `2px solid ${C.amber}`,
                    color: active ? C.navy : C.amber,
                    fontWeight: 800,
                    fontSize: 19,
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                  }}
                >
                  {c.n}
                </div>
                <div style={{ fontSize: 23, lineHeight: 1.3, paddingTop: 2 }}>{c.label}</div>
              </div>
            );
          })}
        </div>
      </div>
    </AbsoluteFill>
  );
};
