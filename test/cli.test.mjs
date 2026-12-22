import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { afterEach, beforeEach, test } from "node:test";
import { fileURLToPath } from "node:url";
import { scan } from "../skill/scripts/check_api_drift.mjs";

const cli = fileURLToPath(new URL("../bin/cli.mjs", import.meta.url));
const checker = fileURLToPath(new URL("../skill/scripts/check_api_drift.mjs", import.meta.url));
let home;

beforeEach(() => { home = mkdtempSync(join(tmpdir(), "asb-")); });
afterEach(() => rmSync(home, { recursive: true, force: true }));

const run = (...args) => spawnSync(process.execPath, [cli, ...args], {
  encoding: "utf8", cwd: home, env: { ...process.env, CLAUDE_CONFIG_DIR: join(home, "user") },
});
const hook = (tool_input) => spawnSync(process.execPath, [checker], {
  encoding: "utf8", input: JSON.stringify({ tool_name: "Write", tool_input }),
});

test("installs the skill and reviewer, and refuses to overwrite without --force", () => {
  assert.equal(run().status, 0);
  assert.ok(existsSync(join(home, "user/skills/anti-slop-blender/SKILL.md")));
  assert.ok(existsSync(join(home, "user/agents/visual-critic.md")));
  assert.equal(run().status, 1);
  assert.equal(run("--force").status, 0);
});

test("hook install keeps existing settings and is not duplicated", () => {
  const file = join(home, ".claude/settings.json");
  mkdirSync(join(home, ".claude"));
  const original = { model: "opus", hooks: { PreToolUse: [{ matcher: "Bash", hooks: [{ type: "command", command: "true" }] }] } };
  writeFileSync(file, JSON.stringify(original));
  assert.equal(run("--project", "--hook").status, 0);
  assert.equal(run("--project", "--hook", "--force").status, 0);
  const settings = JSON.parse(readFileSync(file, "utf8"));
  assert.equal(settings.model, "opus");
  assert.equal(settings.hooks.PreToolUse.length, 2);
  assert.equal(run("uninstall", "--project").status, 0);
  assert.deepEqual(JSON.parse(readFileSync(file, "utf8")), original);
  assert.ok(!existsSync(join(home, ".claude/skills/anti-slop-blender")));
});

test("invalid settings stop the install before any change", () => {
  mkdirSync(join(home, ".claude"));
  writeFileSync(join(home, ".claude/settings.json"), "{ broken");
  assert.equal(run("--project", "--hook").status, 1);
  assert.ok(!existsSync(join(home, ".claude/skills")));
});

test("uninstall keeps an edited reviewer", () => {
  run();
  const agent = join(home, "user/agents/visual-critic.md");
  writeFileSync(agent, "mine");
  run("uninstall");
  assert.equal(readFileSync(agent, "utf8"), "mine");
});

test("unknown options are rejected", () => assert.equal(run("--nope").status, 1));

test("hook blocks removed calls in Python and allows everything else", () => {
  assert.equal(hook({ file_path: "a.py", content: "x = 'BLENDER_EEVEE_NEXT'" }).status, 2);
  assert.equal(hook({ file_path: "a.py", new_string: "g = scene.node_tree" }).status, 2);
  assert.equal(hook({ file_path: "a.md", content: "BLENDER_EEVEE_NEXT" }).status, 0);
  assert.equal(hook({ file_path: "a.py", content: "x = 'BLENDER_EEVEE'" }).status, 0);
});

test("scan covers sockets, video output and comments", () => {
  assert.equal(scan(`n.inputs["Clearcoat"].default_value = 1`).length, 1);
  assert.equal(scan(`n.inputs["Coat Weight"].default_value = 1`).length, 0);
  assert.equal(scan(`s.file_format = "FFMPEG"`).length, 1);
  assert.equal(scan(`s.media_type = "VIDEO"\ns.file_format = "FFMPEG"`).length, 0);
  assert.equal(scan(`# scene.node_tree is gone`).length, 0);
});
