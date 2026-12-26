#!/usr/bin/env node
// Start ram-rent with the Python that is already on this computer. No packages, no install script, no network.
"use strict";
const { spawnSync } = require("child_process");
const path = require("path");

const main = path.join(__dirname, "..", "main.py");
const quiet = { stdio: ["ignore", "pipe", "ignore"], encoding: "utf8", timeout: 20000 };

function isGood(cmd, args) {
  const p = spawnSync(cmd, [...args, "-V"], quiet);
  const m = /^Python 3\.(\d+)/.exec(p.stdout || "");
  return Boolean(m) && Number(m[1]) >= 9;
}

function choices() {
  if (process.platform === "win32") return [["py", ["-3"]], ["python", []], ["python3", []]];
  if (process.platform !== "darwin") return [["python3", []], ["python", []]];
  const more = [["/opt/homebrew/bin/python3", []], ["/usr/local/bin/python3", []], ["/Library/Frameworks/Python.framework/Versions/Current/bin/python3", []]];
  // /usr/bin/python3 opens an install window when Apple's tools are missing, so ask xcode-select first
  return spawnSync("/usr/bin/xcode-select", ["-p"], quiet).status === 0 ? [["/usr/bin/python3", []], ...more] : more;
}

const found = choices().find(([cmd, args]) => isGood(cmd, args));
if (!found) {
  console.error("ram-rent needs Python 3.9 or newer. On a Mac, Apple's tools include it: xcode-select --install");
  process.exit(1);
}
process.on("SIGINT", () => {}); // Ctrl-C goes to the program itself, which ends calmly
const run = spawnSync(found[0], [...found[1], "-X", "utf8", "-I", main, ...process.argv.slice(2)], { stdio: "inherit" });
process.exit(run.status === null ? 1 : run.status);
