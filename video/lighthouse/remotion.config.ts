import { Config } from "@remotion/cli/config";

// Screenshots and narration live in assets/, served to the composition via staticFile().
Config.setPublicDir("./assets");
Config.setVideoImageFormat("jpeg");
Config.setJpegQuality(92);
Config.setOverwriteOutput(true);
