#!/usr/bin/env node
// Encodes a folder of numbered PNG frames to H.264 and checks for black frames.
// node export_video.mjs <frames folder> <output.mp4> [--fps 24] [--crf 16]
import { spawnSync } from "node:child_process";
import { mkdirSync, readdirSync } from "node:fs";
import { dirname, join, resolve } from "node:path";

const args = process.argv.slice(2);
const options = { fps: "24", crf: "16" };
const paths = [];
for (let i = 0; i < args.length; i++) {
  const name = args[i].replace(/^--/, "");
  if (args[i].startsWith("--") && name in options) options[name] = args[++i];
  else paths.push(args[i]);
}

function fail(message) {
  console.error(message);
  process.exit(1);
}

if (paths.length !== 2) fail("Usage: export_video.mjs <frames folder> <output.mp4> [--fps 24] [--crf 16]");
const [folder, output] = paths.map((p) => resolve(p));

const frames = readdirSync(folder)
  .map((name) => name.match(/^(.*?)(\d+)\.png$/i))
  .filter(Boolean)
  .sort((a, b) => Number(a[2]) - Number(b[2]));
if (!frames.length) fail(`No numbered PNG frames in ${folder}`);

const [, prefix, firstNumber] = frames[0];
const first = Number(firstNumber);
frames.forEach((frame, index) => {
  if (frame[1] !== prefix) fail(`Mixed frame names: ${frames[0][0]} and ${frame[0]}`);
  if (Number(frame[2]) !== first + index) fail(`Missing frame ${first + index}`);
});

function ffmpeg(list) {
  const result = spawnSync("ffmpeg", ["-hide_banner", ...list], { encoding: "utf8" });
  if (result.error) fail("FFmpeg was not found on PATH");
  if (result.status !== 0) fail(result.stderr);
  return result.stderr;
}

mkdirSync(dirname(output), { recursive: true });
const pattern = join(folder, `${prefix.replaceAll("%", "%%")}%0${firstNumber.length}d.png`);
ffmpeg(["-y", "-framerate", options.fps, "-start_number", String(first), "-i", pattern,
  "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2", "-c:v", "libx264", "-preset", "slow", "-crf", options.crf,
  "-pix_fmt", "yuv420p", "-movflags", "+faststart", output]);

const minimum = (0.9 / Number(options.fps)).toFixed(4);
const log = ffmpeg(["-i", output, "-vf", `blackdetect=d=${minimum}:pix_th=0.05`, "-an", "-f", "null", "-"]);
const black = log.split(/\r?\n/).filter((line) => line.includes("black_start"));
console.log(`Encoded ${frames.length} frames to ${output}`);
if (black.length) fail(`Black frames found:\n${black.join("\n")}`);
console.log("Black-frame check passed");
