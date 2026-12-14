import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame } from "remotion";
import { ChapterTag, usePop } from "../components";
import { C, cueAt, FONT, FPS } from "../theme";

const ID = "why";

type Row = {
  key: string;
  at: string;
  then: string;
  instead: string;
  bad: string[];
  good: string[];
  diagram: "rest" | "mcp" | "framework";
};
const ROWS: Row[] = [
  {
    key: "rest",
    at: "plain REST",
    then: "Plain REST / gRPC APIs",
    instead: "A2A protocol",
    bad: ["Bespoke endpoint per agent", "Polling and webhooks, each built by hand", "No shared task lifecycle"],
    good: ["Agent Card discovery", "Streaming `working` updates", "Pausable `input_required` tasks", "Structured artifacts"],
    diagram: "rest",
  },
  {
    key: "mcp",
    at: "MCP alone",
    then: "MCP alone",
    instead: "A2A across trust boundaries",
    bad: ["Vertical: one agent → its tools", "Give Research access to the deal room and the wall is gone"],
    good: ["Horizontal: agent ↔ agent", "Each side keeps its own data", "Every hop passes Setu's policy"],
    diagram: "mcp",
  },
  {
    key: "framework",
    at: "single-framework",
    then: "Single-framework multi-agent",
    instead: "Federated A2A + Setu",
    bad: ["One repo, one shared memory", "Breaks across departments and vendors"],
    good: ["Each team hosts its own agent", "Setu: one organizational control plane"],
    diagram: "framework",
  },
];

const Mini: React.FC<{ kind: Row["diagram"]; p: number }> = ({ kind, p }) => {
  const s = { stroke: C.muted, strokeWidth: 2.5, fill: "none" } as const;
  if (kind === "rest")
    return (
      <svg width={180} height={110} opacity={p}>
        {[20, 55, 90].map((y) => (
          <g key={y}>
            <rect x={6} y={y - 12} width={40} height={24} rx={6} {...s} />
            <rect x={134} y={y - 12} width={40} height={24} rx={6} {...s} />
            <path d={`M46 ${y} C 90 ${y - 30}, 90 ${130 - y}, 134 ${130 - y}`} {...s} strokeDasharray="5 5" />
          </g>
        ))}
      </svg>
    );
  if (kind === "mcp")
    return (
      <svg width={180} height={110} opacity={p}>
        <rect x={64} y={6} width={52} height={28} rx={7} stroke={C.public} strokeWidth={2.5} fill="none" />
        {[20, 76, 132].map((x) => (
          <g key={x}>
            <line x1={90} y1={34} x2={x + 14} y2={78} stroke={C.muted} strokeWidth={2} />
            <rect x={x} y={78} width={28} height={22} rx={5} {...s} />
          </g>
        ))}
      </svg>
    );
  return (
    <svg width={180} height={110} opacity={p}>
      <rect x={20} y={10} width={140} height={90} rx={12} {...s} />
      {[45, 90, 135].map((x) => (
        <circle key={x} cx={x} cy={55} r={14} stroke={C.muted} strokeWidth={2.5} fill="none" />
      ))}
    </svg>
  );
};

export const WhyScene: React.FC = () => {
  const f = useCurrentFrame();
  const t = f / FPS;
  const starts = ROWS.map((r) => cueAt(ID, r.at, 2));
  const header = usePop(0.2);
  return (
    <AbsoluteFill style={{ fontFamily: FONT, color: C.paper }}>
      <ChapterTag chapter="4 · Why A2A + Setu" />
      <div style={{ position: "absolute", top: 92, left: 56, opacity: header }}>
        <div style={{ fontSize: 50, fontWeight: 700 }}>Why not just build it with…</div>
      </div>
      <div style={{ position: "absolute", top: 190, left: 56, right: 56, display: "flex", gap: 28 }}>
        {ROWS.map((r, i) => (
          <Column key={r.key} r={r} at={starts[i]} active={t >= starts[i] && (i === ROWS.length - 1 || t < starts[i + 1])} />
        ))}
      </div>
    </AbsoluteFill>
  );
};

const Column: React.FC<{ r: Row; at: number; active: boolean }> = ({ r, at, active }) => {
  const p = usePop(at);
  const f = useCurrentFrame();
  const goodP = interpolate(f / FPS, [at + 2.2, at + 2.8], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const q = Math.min(p, 1);
  return (
    <div
      style={{
        flex: 1,
        borderRadius: 22,
        background: C.navy2,
        border: `2px solid ${active ? C.amber : C.line}`,
        boxShadow: active ? "0 0 40px rgba(245,158,11,0.22)" : "none",
        opacity: q * (active ? 1 : 0.78),
        transform: `translateY(${(1 - q) * 40}px)`,
        overflow: "hidden",
        height: 740,
        display: "flex",
        flexDirection: "column",
      }}
    >
      <div style={{ padding: "26px 28px 18px", display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <div>
          <div style={{ fontSize: 18, color: C.muted, letterSpacing: 2 }}>INSTEAD OF</div>
          <div style={{ fontSize: 32, fontWeight: 700, marginTop: 4, color: C.paper }}>{r.then}</div>
        </div>
        <Mini kind={r.diagram} p={q} />
      </div>
      <div style={{ padding: "0 28px", display: "flex", flexDirection: "column", gap: 10 }}>
        {r.bad.map((b) => (
          <div key={b} style={{ fontSize: 23, color: C.muted, display: "flex", gap: 10 }}>
            <span style={{ color: C.red }}>✕</span>
            <span>{b}</span>
          </div>
        ))}
      </div>
      <div
        style={{
          marginTop: "auto",
          padding: "22px 28px 30px",
          height: 300,
          boxSizing: "border-box",
          background: C.amberSoft,
          borderTop: `2px solid ${C.amber}`,
          opacity: goodP,
          transform: `translateY(${(1 - goodP) * 20}px)`,
        }}
      >
        <div style={{ fontSize: 18, color: C.amber, letterSpacing: 2, fontWeight: 700 }}>WITH</div>
        <div style={{ fontSize: 30, fontWeight: 700, marginTop: 4 }}>{r.instead}</div>
        <div style={{ marginTop: 14, display: "flex", flexDirection: "column", gap: 10 }}>
          {r.good.map((g) => (
            <div key={g} style={{ fontSize: 23, display: "flex", gap: 10 }}>
              <span style={{ color: C.amber }}>✓</span>
              <span>{g.replace(/`/g, "")}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
