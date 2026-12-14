import React from "react";
import { AbsoluteFill, Easing, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { C, Cue, FONT, FPS, LEAD } from "./theme";

export const ease = Easing.bezier(0.33, 0, 0.2, 1);

/** 0 → 1 over `dur` seconds starting at `at` seconds. */
export const useAppear = (at: number, dur = 0.5) => {
  const f = useCurrentFrame();
  return interpolate(f, [at * FPS, (at + dur) * FPS], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: ease,
  });
};

export const usePop = (at: number) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  return spring({ frame: f - at * fps, fps, config: { damping: 14, stiffness: 140 } });
};

/** Fades a whole scene in and out so consecutive scenes dissolve through navy. */
export const SceneFade: React.FC<{ frames: number; children: React.ReactNode }> = ({ frames, children }) => {
  const f = useCurrentFrame();
  const o = interpolate(f, [0, 10, frames - 12, frames], [0, 1, 1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  return <AbsoluteFill style={{ opacity: o }}>{children}</AbsoluteFill>;
};

export const Background: React.FC = () => (
  <AbsoluteFill
    style={{
      background: `radial-gradient(1200px 700px at 78% 8%, rgba(245,158,11,0.10), transparent 60%),
        radial-gradient(900px 600px at 8% 100%, rgba(56,189,248,0.07), transparent 60%), ${C.navy}`,
    }}
  >
    <AbsoluteFill
      style={{
        backgroundImage: `linear-gradient(${C.navy2} 1px, transparent 1px), linear-gradient(90deg, ${C.navy2} 1px, transparent 1px)`,
        backgroundSize: "64px 64px",
        opacity: 0.35,
      }}
    />
  </AbsoluteFill>
);

/** Burned-in captions, driven by the sentence timings in the narration manifest. */
export const Captions: React.FC<{ cues: Cue[] }> = ({ cues }) => {
  const f = useCurrentFrame();
  const t = f / FPS - LEAD;
  const cue = cues.find((c) => t >= c.start && t < c.end);
  if (!cue) return null;
  const local = (t - cue.start) * FPS;
  const o = interpolate(local, [0, 5], [0, 1], { extrapolateRight: "clamp" });
  return (
    <div
      style={{
        position: "absolute",
        left: 0,
        right: 0,
        bottom: 26,
        display: "flex",
        justifyContent: "center",
        pointerEvents: "none",
      }}
    >
      <div
        style={{
          maxWidth: 1560,
          padding: "12px 28px",
          borderRadius: 14,
          background: "rgba(8, 13, 26, 0.86)",
          border: `1px solid ${C.line}`,
          color: C.paper,
          fontFamily: FONT,
          fontSize: 34,
          lineHeight: 1.3,
          textAlign: "center",
          opacity: o,
          boxShadow: "0 10px 30px rgba(0,0,0,0.35)",
        }}
      >
        {cue.text}
      </div>
    </div>
  );
};

export const ChapterTag: React.FC<{ chapter: string }> = ({ chapter }) => (
  <div
    style={{
      position: "absolute",
      left: 56,
      top: 34,
      display: "flex",
      alignItems: "center",
      gap: 14,
      fontFamily: FONT,
      color: C.muted,
      fontSize: 22,
      letterSpacing: 2,
      textTransform: "uppercase",
    }}
  >
    <div style={{ width: 12, height: 12, borderRadius: 3, background: C.amber }} />
    <span style={{ color: C.paper, fontWeight: 600 }}>Project Lighthouse</span>
    <span>·</span>
    <span>{chapter}</span>
  </div>
);

export const Pill: React.FC<{ color: string; children: React.ReactNode; size?: number }> = ({
  color,
  children,
  size = 20,
}) => (
  <span
    style={{
      display: "inline-block",
      padding: "4px 12px",
      borderRadius: 999,
      border: `1.5px solid ${color}`,
      color,
      fontSize: size,
      fontWeight: 600,
      background: "rgba(255,255,255,0.03)",
      whiteSpace: "nowrap",
    }}
  >
    {children}
  </span>
);

export type PersonKey = "dan" | "priya" | "carla" | "admin";
export const PEOPLE: Record<PersonKey, { name: string; initials: string; dept: string; side: string; color: string; does: string }> = {
  dan: { name: "Dan Whitaker", initials: "DW", dept: "Advisory", side: "Private side", color: C.private, does: "Works the deal" },
  priya: { name: "Priya Nair", initials: "PN", dept: "Research", side: "Public side", color: C.public, does: "Publishes research" },
  carla: { name: "Carla Mendes", initials: "CM", dept: "Compliance Desk", side: "Oversight", color: C.oversight, does: "Reviews exceptions" },
  admin: { name: "Lighthouse Admin", initials: "LA", dept: "Platform", side: "Auditor", color: C.auditor, does: "Proves what happened" },
};

export const Avatar: React.FC<{ who: PersonKey; size?: number }> = ({ who, size = 64 }) => {
  const p = PEOPLE[who];
  return (
    <div
      style={{
        width: size,
        height: size,
        borderRadius: size / 2,
        background: `${p.color}22`,
        border: `2px solid ${p.color}`,
        color: p.color,
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        fontFamily: FONT,
        fontWeight: 700,
        fontSize: size * 0.36,
        flexShrink: 0,
      }}
    >
      {p.initials}
    </div>
  );
};
