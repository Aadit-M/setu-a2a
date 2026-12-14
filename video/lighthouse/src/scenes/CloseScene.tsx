import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame } from "remotion";
import { ChapterTag, usePop } from "../components";
import { C, cueAt, FONT, FPS } from "../theme";

const ID = "close";

const BENEFITS: [string, string, string, string][] = [
  ["01", "Speed without surrendering Chinese walls", "Agents work across departments; the barrier is enforced by lineage, not hope.", "AI speed"],
  ["02", "Human oversight only on exceptions", "Four-eyes approval triggers on held claims, not on every request.", "exceptions"],
  ["03", "Need-to-know, both ways", "Research never learns why; Compliance sees only what was flagged.", "both directions"],
  ["04", "Regulator-ready proof", "Ed25519-signed results and a hash-chained audit log anyone can verify.", "cryptographic"],
];

export const CloseScene: React.FC<{ frames: number }> = ({ frames }) => {
  const f = useCurrentFrame();
  const t = f / FPS;
  const tEnd = cueAt(ID, "Project Lighthouse, on Setu", 11);
  const end = usePop(tEnd);
  const tilesOut = interpolate(t, [tEnd - 0.3, tEnd + 0.3], [1, 0.25], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <AbsoluteFill style={{ fontFamily: FONT, color: C.paper }}>
      <ChapterTag chapter="5 · Business benefits" />
      <div style={{ position: "absolute", top: 190, left: 80, right: 80, display: "grid", gridTemplateColumns: "1fr 1fr", gap: 30, opacity: tilesOut }}>
        {BENEFITS.map(([icon, title, sub, at]) => (
          <Tile key={title} icon={icon} title={title} sub={sub} at={cueAt(ID, at, 1)} />
        ))}
      </div>
      <div
        style={{
          position: "absolute",
          left: 0,
          right: 0,
          top: 330,
          textAlign: "center",
          opacity: Math.min(end, 1),
          transform: `scale(${0.92 + 0.08 * Math.min(end, 1)})`,
        }}
      >
        <div
          style={{
            display: "inline-block",
            padding: "40px 70px",
            borderRadius: 28,
            background: "rgba(15,23,42,0.94)",
            border: `3px solid ${C.amber}`,
            boxShadow: "0 30px 90px rgba(0,0,0,0.6)",
          }}
        >
          <div style={{ fontSize: 30, color: C.amber, letterSpacing: 6, fontWeight: 700 }}>PROJECT LIGHTHOUSE</div>
          <div style={{ fontSize: 76, fontWeight: 800, marginTop: 10 }}>on Setu</div>
          <div style={{ fontSize: 26, color: C.muted, marginTop: 16 }}>
            The governed A2A hub · fictional firm, real software, live captures
          </div>
        </div>
      </div>
      {void frames}
    </AbsoluteFill>
  );
};

const Tile: React.FC<{ icon: string; title: string; sub: string; at: number }> = ({ icon, title, sub, at }) => {
  const p = Math.min(usePop(at), 1);
  return (
    <div
      style={{
        padding: "34px 36px",
        borderRadius: 22,
        background: C.navy2,
        border: `1px solid ${C.line}`,
        borderLeft: `6px solid ${C.amber}`,
        opacity: p,
        transform: `translateY(${(1 - p) * 30}px)`,
        display: "flex",
        gap: 26,
        alignItems: "flex-start",
        minHeight: 200,
      }}
    >
      <div
        style={{
          width: 74,
          height: 74,
          borderRadius: 18,
          background: C.amberSoft,
          color: C.amber,
          fontSize: 30, fontWeight: 800,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          flexShrink: 0,
        }}
      >
        {icon}
      </div>
      <div>
        <div style={{ fontSize: 36, fontWeight: 700, lineHeight: 1.15 }}>{title}</div>
        <div style={{ fontSize: 24, color: C.muted, marginTop: 12, lineHeight: 1.35 }}>{sub}</div>
      </div>
    </div>
  );
};
