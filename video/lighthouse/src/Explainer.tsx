import React from "react";
import { AbsoluteFill, Audio, Sequence, staticFile, useCurrentFrame } from "remotion";
import { Background, Captions, SceneFade } from "./components";
import { ArchitectureScene } from "./scenes/ArchitectureScene";
import { CloseScene } from "./scenes/CloseScene";
import { ProblemScene } from "./scenes/ProblemScene";
import { ShotScene } from "./scenes/ShotScene";
import { WhyScene } from "./scenes/WhyScene";
import { SHOT_SCENES } from "./shots";
import { C, FPS, LEAD, manifest, sceneFrames, SceneAudio } from "./theme";

type Placed = { audio: SceneAudio; from: number; frames: number };

const placed: Placed[] = [];
{
  let from = 0;
  for (const audio of manifest.scenes) {
    const frames = sceneFrames(audio);
    placed.push({ audio, from, frames });
    from += frames;
  }
}
export const totalFrames = placed.reduce((a, p) => a + p.frames, 0);

const Body: React.FC<{ p: Placed }> = ({ p }) => {
  const { id, chapter } = p.audio;
  if (id === "problem") return <ProblemScene frames={p.frames} />;
  if (id === "architecture") return <ArchitectureScene />;
  if (id === "why") return <WhyScene />;
  if (id === "close") return <CloseScene frames={p.frames} />;
  const def = SHOT_SCENES.find((d) => d.id === id);
  if (!def) throw new Error(`no visual for scene ${id}`);
  return <ShotScene def={def} frames={p.frames} chapter={chapter} />;
};

/** Thin progress bar, segmented by chapter. */
const Progress: React.FC = () => {
  const f = useCurrentFrame();
  const chapters: { name: string; from: number; to: number }[] = [];
  for (const p of placed) {
    const last = chapters[chapters.length - 1];
    if (last && last.name === p.audio.chapter) last.to = p.from + p.frames;
    else chapters.push({ name: p.audio.chapter, from: p.from, to: p.from + p.frames });
  }
  return (
    <div style={{ position: "absolute", left: 0, right: 0, bottom: 0, height: 6, display: "flex", gap: 4 }}>
      {chapters.map((c) => {
        const fill = Math.min(Math.max((f - c.from) / (c.to - c.from), 0), 1);
        return (
          <div key={c.name} style={{ flex: c.to - c.from, background: C.navy3, position: "relative" }}>
            <div style={{ position: "absolute", inset: 0, width: `${fill * 100}%`, background: C.amber }} />
          </div>
        );
      })}
    </div>
  );
};

export const Explainer: React.FC = () => (
  <AbsoluteFill style={{ background: C.navy }}>
    <Background />
    {placed.map((p) => (
      <Sequence key={p.audio.id} from={p.from} durationInFrames={p.frames} name={p.audio.id}>
        <SceneFade frames={p.frames}>
          <Body p={p} />
        </SceneFade>
        <Sequence from={Math.round(LEAD * FPS)} layout="none">
          <Audio src={staticFile(p.audio.audio)} />
        </Sequence>
        <Captions cues={p.audio.cues} />
      </Sequence>
    ))}
    <Progress />
  </AbsoluteFill>
);
