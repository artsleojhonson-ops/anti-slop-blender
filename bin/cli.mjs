#!/usr/bin/env node
import { cpSync, existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const NAME = "anti-slop-blender";
const packageRoot = join(dirname(fileURLToPath(import.meta.url)), "..");
const source = join(packageRoot, "skill");

const HELP = `anti-slop-blender

Usage
  anti-slop-blender [install]     Install the skill for your user account
  anti-slop-blender uninstall     Remove the skill, reviewer and hook
  anti-slop-blender check <file>  Check Blender scripts for removed API calls

Options
  --project     Use ./.claude in the current folder instead of your user account
  --hook        Also block scripts that use removed Blender calls before they are saved
  --force       Replace an existing installation
  --help        Show this text
  --version     Show the version`;

const args = process.argv.slice(2);
const flags = new Set(args.filter((a) => a.startsWith("-")));
const [command = "install", ...rest] = args.filter((a) => !a.startsWith("-"));

const project = flags.has("--project");
const root = project ? resolve(".claude") : process.env.CLAUDE_CONFIG_DIR || join(homedir(), ".claude");
const skillDir = join(root, "skills", NAME);
const agentFile = join(root, "agents", "visual-critic.md");
const settingsFile = join(root, "settings.json");
const isOurs = (entry) => entry.hooks?.some((h) => h.command?.includes(`${NAME}/scripts/check_api_drift.mjs`));

function fail(message) {
  console.error(message);
  process.exit(1);
}

function readSettings() {
  if (!existsSync(settingsFile)) return {};
  try {
    return JSON.parse(readFileSync(settingsFile, "utf8"));
  } catch {
    fail(`${settingsFile} is not valid JSON. Nothing was changed.`);
  }
}

function saveSettings(settings) {
  writeFileSync(settingsFile, JSON.stringify(settings, null, 2) + "\n");
}

function install() {
  const taken = [skillDir, agentFile].filter(existsSync);
  if (taken.length && !flags.has("--force")) {
    fail(`Already present:\n  ${taken.join("\n  ")}\nRun again with --force to replace.`);
  }
  const settings = flags.has("--hook") ? readSettings() : null;

  rmSync(skillDir, { recursive: true, force: true });
  mkdirSync(dirname(skillDir), { recursive: true });
  mkdirSync(dirname(agentFile), { recursive: true });
  cpSync(source, skillDir, { recursive: true, filter: (path) => !path.includes("__pycache__") });
  cpSync(join(source, "agents", "visual-critic.md"), agentFile);
  console.log(`Installed skill     ${skillDir}\nInstalled reviewer  ${agentFile}`);

  if (settings) {
    const base = project ? "$CLAUDE_PROJECT_DIR/.claude" : root.replaceAll("\\", "/");
    const hook = {
      matcher: "Write|Edit|MultiEdit",
      hooks: [{ type: "command", command: `node "${base}/skills/${NAME}/scripts/check_api_drift.mjs"` }],
    };
    settings.hooks ??= {};
    settings.hooks.PreToolUse = [...(settings.hooks.PreToolUse ?? []).filter((e) => !isOurs(e)), hook];
    saveSettings(settings);
    console.log(`Added hook          ${settingsFile}`);
  }
  console.log("\nStart a new Claude Code session, then ask for a Blender scene or type /anti-slop-blender.");
}

function uninstall() {
  const settings = readSettings();
  rmSync(skillDir, { recursive: true, force: true });
  const shipped = readFileSync(join(source, "agents", "visual-critic.md"), "utf8");
  if (existsSync(agentFile)) {
    if (readFileSync(agentFile, "utf8") === shipped) rmSync(agentFile);
    else console.log(`Kept ${agentFile} because it was edited`);
  }
  const hooks = settings.hooks?.PreToolUse;
  if (hooks?.some(isOurs)) {
    settings.hooks.PreToolUse = hooks.filter((entry) => !isOurs(entry));
    if (!settings.hooks.PreToolUse.length) delete settings.hooks.PreToolUse;
    if (!Object.keys(settings.hooks).length) delete settings.hooks;
    saveSettings(settings);
  }
  console.log(`Removed ${NAME} from ${root}`);
}

const known = new Set(["--project", "--hook", "--force", "--help", "-h", "--version", "-v"]);
const unknown = [...flags].find((flag) => !known.has(flag));

if (unknown) fail(`Unknown option ${unknown}\n\n${HELP}`);
else if (flags.has("--help") || flags.has("-h")) console.log(HELP);
else if (flags.has("--version") || flags.has("-v")) {
  console.log(JSON.parse(readFileSync(join(packageRoot, "package.json"), "utf8")).version);
} else if (command === "install") install();
else if (command === "uninstall") uninstall();
else if (command === "check") {
  if (!rest.length) fail("Name at least one Python file");
  const script = join(source, "scripts", "check_api_drift.mjs");
  process.exitCode = spawnSync(process.execPath, [script, ...rest], { stdio: "inherit" }).status ?? 1;
} else fail(`Unknown command ${command}\n\n${HELP}`);
