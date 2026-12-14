import React from "react";
import { Composition } from "remotion";
import { Explainer, totalFrames } from "./Explainer";
import { FPS, H, W } from "./theme";

export const RemotionRoot: React.FC = () => (
  <Composition id="Explainer" component={Explainer} durationInFrames={totalFrames} fps={FPS} width={W} height={H} />
);
