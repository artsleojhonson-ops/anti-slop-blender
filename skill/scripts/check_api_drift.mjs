#!/usr/bin/env node
// Rejects Blender calls that no longer exist in 5.x.
// Direct use:  node check_api_drift.mjs scene.py [more.py]
// Hook use:    receives the pending edit as JSON on stdin; exit code 2 blocks it.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

const RULES = [
  [/BLENDER_EEVEE_NEXT/, "Use BLENDER_EEVEE"],
  [/\bscene\.node_tree\b/, 'Use scene.compositing_node_group with a "CompositorNodeTree" group'],
  [/\bCompositorNodeComposite\b/, "Use NodeGroupOutput with an Image output socket"],
  [/\bCompositorNodeMixRGB\b/, "Use ShaderNodeMix"],
  [/\bShaderNodeMixRGB\b/, 'Use ShaderNodeMix with data_type = "RGBA"'],
  [/\bShaderNodeTexMusgrave\b/, "Use ShaderNodeTexNoise and set noise_type"],
  [/\.use_auto_smooth\b/, "Use bpy.ops.object.shade_auto_smooth()"],
  [/\baction\.fcurves\b/, "Use action.layers[0].strips[0].channelbags[0].fcurves"],
  [
    /inputs\[\s*["'](Subsurface|Subsurface Color|Clearcoat|Clearcoat Roughness|Transmission|Specular|Sheen|Emission)["']\s*\]/,
    "Use the current socket name, such as Subsurface Weight, Coat Weight, Transmission Weight, Specular IOR Level or Emission Color",
  ],
];

export function scan(source, { wholeFile = true } = {}) {
  const problems = [];
  source.split(/\r?\n/).forEach((line, index) => {
    if (/^\s*#/.test(line)) return;
    for (const [pattern, fix] of RULES) {
      const match = line.match(pattern);
      if (match) problems.push({ line: index + 1, found: match[0], fix });
    }
    if (wholeFile && /file_format\s*=\s*["']FFMPEG["']/.test(line) && !/media_type\s*=\s*["']VIDEO["']/.test(source)) {
      problems.push({ line: index + 1, found: 'file_format = "FFMPEG"', fix: 'Set image_settings.media_type = "VIDEO" first' });
    }
  });
  return problems;
}

function report(name, problems) {
  for (const p of problems) console.error(`${name}:${p.line}  ${p.found}  ->  ${p.fix}`);
}

function runHook() {
  let event;
  try {
    event = JSON.parse(readFileSync(0, "utf8"));
  } catch {
    return 0;
  }
  const input = event.tool_input ?? {};
  const file = input.file_path ?? "";
  if (!file.endsWith(".py")) return 0;
  const wholeFile = typeof input.content === "string";
  const text = wholeFile
    ? input.content
    : [input.new_string, ...(input.edits ?? []).map((e) => e.new_string)].filter(Boolean).join("\n");
  const problems = scan(text, { wholeFile });
  if (!problems.length) return 0;
  console.error("Blocked: this script uses calls removed from Blender 5.x.");
  report(file, problems);
  return 2;
}

function runFiles(files) {
  let failed = false;
  for (const file of files) {
    const problems = scan(readFileSync(file, "utf8"));
    report(file, problems);
    failed ||= problems.length > 0;
  }
  if (!failed) console.log(`OK: ${files.length} file(s) checked`);
  return failed ? 1 : 0;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const files = process.argv.slice(2);
  process.exitCode = files.length ? runFiles(files) : runHook();
}
