import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame } from "remotion";
import { ChapterTag, useAppear, usePop } from "../components";
import { C, cueAt, FONT, FPS, MONO } from "../theme";

const ID = "architecture";

type Agent = { name: string; port: string; dept: string; color: string; x: number; y: number; at: string };
const AGENTS: Agent[] = [
  { name: "Deal-Analyst", port: ":9401", dept: "Advisory · private side", color: C.private, x: 260, y: 360, at: "Deal-Analyst" },
  { name: "Research-Analyst", port: ":9402", dept: "Research · public side", color: C.public, x: 1660, y: 360, at: "Research-Analyst" },
  { name: "Compliance-Reviewer", port: ":9403", dept: "Compliance Desk", color: C.oversight, x: 960, y: 860, at: "Compliance-Reviewer" },
];
const BOXW = 420;
const HUB = { x: 960, y: 470, w: 640, h: 420 };

const CONTROLS: [string, string, string][] = [
  ["A2A facade", "speaks A2A on both sides", "A2A on both"],
  ["Policy engine", "deterministic rules, default-deny", "deterministic"],
  ["Delegations", "rooted in a real person", "delegation"],
  ["Four-eyes approvals", "pause until a human decides", "four-eyes"],
  ["Ed25519 signing", "every result is signed", "signs every"],
  ["Audit log", "append-only, hash-chained", "hash-chained"],
];

const AgentBox: React.FC<{ a: Agent }> = ({ a }) => {
  const p = usePop(cueAt(ID, a.at, 1));
  return (
    <div
      style={{
        position: "absolute",
        left: a.x - BOXW / 2,
        top: a.y - 78,
        width: BOXW,
        height: 156,
        borderRadius: 18,
        background: C.navy2,
        border: `2px solid ${a.color}`,
        padding: "20px 24px",
        boxSizing: "border-box",
        opacity: Math.min(p, 1),
        transform: `scale(${0.85 + 0.15 * Math.min(p, 1)})`,
      }}
    >
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline" }}>
        <div style={{ fontSize: 28, fontWeight: 700, whiteSpace: "nowrap" }}>{a.name}</div>
        <div style={{ fontFamily: MONO, color: a.color, fontSize: 24 }}>{a.port}</div>
      </div>
      <div style={{ fontSize: 21, color: a.color, marginTop: 8 }}>{a.dept}</div>
      <div style={{ fontSize: 18, color: C.muted, marginTop: 6 }}>independently hosted A2A agent</div>
    </div>
  );
};

export const ArchitectureScene: React.FC = () => {
  const f = useCurrentFrame();
  const t = f / FPS;
  const tHub = cueAt(ID, "goes through Setu", 7);
  const tDirect = cueAt(ID, "never talk", 5);
  const tNoLLM = cueAt(ID, "No language model", 25);
  const hub = usePop(tHub);
  const direct = useAppear(tDirect);
  const banner = usePop(tNoLLM);

  // Edges from each agent to the hub; packets flow once the hub is up.
  const edges = AGENTS.map((a) => {
    const hx = a.y > HUB.y + 100 ? HUB.x : a.x < HUB.x ? HUB.x - HUB.w / 2 : HUB.x + HUB.w / 2;
    const hy = a.y > HUB.y + 100 ? HUB.y + HUB.h / 2 : a.y + 20;
    const ax = a.y > HUB.y + 100 ? a.x : a.x < HUB.x ? a.x + BOXW / 2 : a.x - BOXW / 2;
    const ay = a.y > HUB.y + 100 ? a.y - 78 : a.y + 20;
    return { a, ax, ay, hx, hy };
  });
  const flow = interpolate(t, [tHub, tHub + 1], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

  return (
    <AbsoluteFill style={{ fontFamily: FONT, color: C.paper }}>
      <ChapterTag chapter="2 · Architecture" />
      <svg width={1920} height={1080} style={{ position: "absolute", inset: 0 }}>
        {/* The direct path that does not exist. */}
        <g opacity={direct * (1 - hub * 0.4)}>
          <line x1={440} y1={225} x2={1480} y2={225} stroke={C.red} strokeWidth={3} strokeDasharray="12 12" />
          <rect x={860} y={201} width={200} height={48} rx={24} fill={C.navy} stroke={C.red} strokeWidth={2} />
          <text x={960} y={233} textAnchor="middle" fill={C.red} fontSize={22} fontFamily={FONT} fontWeight={700}>
            no direct path
          </text>
        </g>
        {edges.map(({ a, ax, ay, hx, hy }) => (
          <g key={a.name} opacity={flow}>
            <line x1={ax} y1={ay} x2={hx} y2={hy} stroke={a.color} strokeWidth={3} opacity={0.7} />
            {[0, 0.33, 0.66].map((k) => {
              const u = ((t * 0.45 + k) % 1 + 1) % 1;
              const back = a.name === "Research-Analyst" ? 1 - u : u;
              return <circle key={k} cx={ax + (hx - ax) * back} cy={ay + (hy - ay) * back} r={6} fill={a.color} />;
            })}
          </g>
        ))}
      </svg>
      {AGENTS.map((a) => (
        <AgentBox key={a.name} a={a} />
      ))}

      {/* Setu hub */}
      <div
        style={{
          position: "absolute",
          left: HUB.x - HUB.w / 2,
          top: HUB.y - HUB.h / 2,
          width: HUB.w,
          height: HUB.h,
          borderRadius: 26,
          background: `linear-gradient(180deg, ${C.navy3}, ${C.navy2})`,
          border: `3px solid ${C.amber}`,
          boxShadow: `0 0 60px rgba(245,158,11,${0.25 * Math.min(hub, 1)})`,
          opacity: Math.min(hub, 1),
          transform: `scale(${0.9 + 0.1 * Math.min(hub, 1)})`,
          padding: "26px 30px",
          boxSizing: "border-box",
        }}
      >
        <div style={{ display: "flex", alignItems: "baseline", justifyContent: "space-between" }}>
          <div style={{ fontSize: 46, fontWeight: 800, color: C.amber }}>Setu</div>
          <div style={{ fontSize: 20, color: C.muted }}>governed A2A hub</div>
        </div>
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 14, marginTop: 18 }}>
          {CONTROLS.map(([name, sub, at]) => (
            <Control key={name} name={name} sub={sub} at={cueAt(ID, at, tHub + 1)} />
          ))}
        </div>
      </div>

      {/* No LLM banner */}
      <div
        style={{
          position: "absolute",
          top: 118,
          left: 0,
          right: 0,
          display: "flex",
          justifyContent: "center",
          opacity: Math.min(banner, 1),
          transform: `translateY(${(1 - Math.min(banner, 1)) * -20}px)`,
        }}
      >
        <div
          style={{
            padding: "14px 34px",
            borderRadius: 999,
            background: C.amber,
            color: C.navy,
            fontSize: 32,
            fontWeight: 800,
          }}
        >
          No LLM sits in the governance path
        </div>
      </div>
    </AbsoluteFill>
  );
};

const Control: React.FC<{ name: string; sub: string; at: number }> = ({ name, sub, at }) => {
  const p = useAppear(at, 0.35);
  return (
    <div
      style={{
        padding: "12px 16px",
        borderRadius: 12,
        background: p > 0.5 ? C.amberSoft : "rgba(255,255,255,0.03)",
        border: `1.5px solid ${p > 0.5 ? C.amber : C.line}`,
        opacity: 0.35 + 0.65 * p,
      }}
    >
      <div style={{ fontSize: 23, fontWeight: 700, color: p > 0.5 ? C.paper : C.muted }}>{name}</div>
      <div style={{ fontSize: 17, color: C.muted, marginTop: 2 }}>{sub}</div>
    </div>
  );
};
