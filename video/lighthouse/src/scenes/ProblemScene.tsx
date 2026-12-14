import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame } from "remotion";
import { Avatar, ChapterTag, PEOPLE, PersonKey, Pill, useAppear, usePop } from "../components";
import { C, cueAt, FONT, FPS } from "../theme";

const ID = "problem";

const Doc: React.FC<{ label: string; color: string; tag: string }> = ({ label, color, tag }) => (
  <div
    style={{
      width: 230,
      padding: "18px 18px",
      borderRadius: 14,
      background: C.navy2,
      border: `2px solid ${color}`,
      color: C.paper,
      fontSize: 22,
      lineHeight: 1.25,
    }}
  >
    <div style={{ color, fontSize: 15, fontWeight: 700, letterSpacing: 2, marginBottom: 6 }}>{tag}</div>
    {label}
  </div>
);

const Arrow: React.FC<{ p: number; color?: string; dashed?: boolean }> = ({ p, color = C.muted, dashed }) => (
  <svg width={90} height={30} style={{ opacity: p }}>
    <line x1={4} y1={15} x2={4 + 74 * p} y2={15} stroke={color} strokeWidth={4} strokeDasharray={dashed ? "8 7" : undefined} />
    <polygon points="78,5 90,15 78,25" fill={color} opacity={p > 0.9 ? 1 : 0} />
  </svg>
);

export const ProblemScene: React.FC<{ frames: number }> = ({ frames }) => {
  const f = useCurrentFrame();
  const t = f / FPS;
  const tPara = cueAt(ID, "paraphrasing", 9);
  const tStory = cueAt(ID, "This is Project Lighthouse", 15);
  const tDeal = cueAt(ID, "Harbor Foods", 19);
  const tCast: [PersonKey, number][] = [
    ["dan", cueAt(ID, "Dan works", 22)],
    ["priya", cueAt(ID, "Priya", 24)],
    ["carla", cueAt(ID, "Carla", 26)],
    ["admin", cueAt(ID, "auditor", 28)],
  ];

  const title = usePop(0.2);
  // Phase 1: the problem diagram; phase 2: title + deal + cast.
  const phase1Out = interpolate(t, [tStory - 0.6, tStory], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const wall = useAppear(cueAt(ID, "Traditional", 4));
  const lock = useAppear(cueAt(ID, "wrong folder", 6));
  const leak1 = useAppear(tPara - 1.2);
  const leak2 = useAppear(tPara);
  const leak3 = useAppear(tPara + 1.2);
  const story = useAppear(tStory, 0.7);
  const deal = usePop(tDeal);

  const titleY = interpolate(t, [tStory - 0.4, tStory + 0.6], [0, -1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

  return (
    <AbsoluteFill style={{ fontFamily: FONT, color: C.paper }}>
      <ChapterTag chapter="1 · The problem" />

      {/* Opening title, which moves up and gives way to the problem diagram. */}
      <div
        style={{
          position: "absolute",
          top: 150,
          left: 0,
          right: 0,
          textAlign: "center",
          opacity: title * phase1Out,
          transform: `scale(${0.94 + 0.06 * title})`,
        }}
      >
        <div style={{ fontSize: 30, color: C.amber, letterSpacing: 6, fontWeight: 700 }}>PROJECT LIGHTHOUSE ON SETU</div>
        <div style={{ fontSize: 58, fontWeight: 700, marginTop: 14, lineHeight: 1.12 }}>
          An information barrier that sees derived leaks
        </div>
      </div>

      {/* The problem: walls stop people at folders, not agents paraphrasing. */}
      <div style={{ position: "absolute", top: 380, left: 120, right: 120, opacity: phase1Out }}>
        <div style={{ display: "flex", gap: 60, justifyContent: "center" }}>
          <div style={{ opacity: wall, transform: `translateY(${(1 - wall) * 30}px)`, width: 640 }}>
            <div style={{ fontSize: 24, color: C.muted, marginBottom: 18, letterSpacing: 2 }}>WHAT TODAY'S WALLS STOP</div>
            <div style={{ display: "flex", alignItems: "center", gap: 16 }}>
              <Avatar who="priya" size={70} />
              <Arrow p={lock} />
              <div style={{ position: "relative" }}>
                <Doc tag="PRIVATE" color={C.private} label="Deal folder: Cascade financials" />
                <div
                  style={{
                    position: "absolute",
                    right: -22,
                    top: -22,
                    width: 52,
                    height: 52,
                    borderRadius: 26,
                    background: C.green,
                    color: C.navy,
                    fontSize: 30,
                    fontWeight: 900,
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                    opacity: lock,
                  }}
                >
                  ✓
                </div>
              </div>
            </div>
            <div style={{ marginTop: 18, fontSize: 24, color: C.paper, opacity: lock }}>A person can't open the wrong folder.</div>
          </div>
          <div style={{ width: 2, background: C.line }} />
          <div style={{ opacity: leak1, transform: `translateY(${(1 - leak1) * 30}px)`, width: 820 }}>
            <div style={{ fontSize: 24, color: C.muted, marginBottom: 18, letterSpacing: 2 }}>WHAT THEY MISS</div>
            <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
              <Doc tag="PRIVATE" color={C.private} label="Confidential deal file" />
              <Arrow p={leak1} />
              <div style={{ opacity: leak2 }}>
                <Doc tag="AI AGENT" color={C.amber} label='"Harmless" sector summary' />
              </div>
              <Arrow p={leak3} color={C.red} dashed />
              <div style={{ opacity: leak3 }}>
                <Doc tag="PUBLIC" color={C.public} label="Published research note" />
              </div>
            </div>
            <div style={{ marginTop: 18, fontSize: 24, color: C.red, opacity: leak3 }}>
              Nobody copied the secret. It leaked anyway, paraphrased.
            </div>
          </div>
        </div>
      </div>

      {/* The story and its cast. */}
      <div style={{ position: "absolute", top: 120, left: 0, right: 0, textAlign: "center", opacity: story, transform: `translateY(${(1 + titleY) * 20}px)` }}>
        <div style={{ fontSize: 26, color: C.amber, letterSpacing: 6, fontWeight: 700 }}>PROJECT LIGHTHOUSE</div>
        <div style={{ fontSize: 56, fontWeight: 700, marginTop: 10 }}>The story of a secret that nobody copied</div>
      </div>
      <div
        style={{
          position: "absolute",
          top: 290,
          left: 0,
          right: 0,
          display: "flex",
          justifyContent: "center",
          opacity: deal * story,
          transform: `scale(${0.9 + 0.1 * deal})`,
        }}
      >
        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: 26,
            padding: "18px 34px",
            borderRadius: 16,
            background: C.navy2,
            border: `1px solid ${C.line}`,
            fontSize: 32,
          }}
        >
          <b>Harbor Foods</b>
          <span style={{ color: C.amber }}>secretly acquiring →</span>
          <b>Cascade Dairy</b>
          <Pill color={C.muted} size={18}>
            fictional
          </Pill>
        </div>
      </div>
      <div style={{ position: "absolute", top: 450, left: 110, right: 110, display: "flex", gap: 28, justifyContent: "center" }}>
        {tCast.map(([who, at]) => (
          <CastCard key={who} who={who} at={at} />
        ))}
      </div>
      {void frames}
    </AbsoluteFill>
  );
};

const CastCard: React.FC<{ who: PersonKey; at: number }> = ({ who, at }) => {
  const p = usePop(at);
  const person = PEOPLE[who];
  return (
    <div
      style={{
        width: 390,
        padding: "30px 26px",
        borderRadius: 20,
        background: C.navy2,
        border: `1px solid ${C.line}`,
        borderTop: `5px solid ${person.color}`,
        opacity: Math.min(p, 1),
        transform: `translateY(${(1 - p) * 40}px)`,
        display: "flex",
        flexDirection: "column",
        gap: 14,
      }}
    >
      <Avatar who={who} size={84} />
      <div style={{ fontSize: 32, fontWeight: 700 }}>{person.name}</div>
      <div style={{ fontSize: 23, color: person.color, fontWeight: 600 }}>
        {person.dept} · {person.side}
      </div>
      <div style={{ fontSize: 22, color: C.muted }}>{person.does}</div>
    </div>
  );
};
