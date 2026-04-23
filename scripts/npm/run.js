const { spawnSync } = require("node:child_process");
const fs = require("node:fs");
const path = require("node:path");

const rootDir = path.resolve(__dirname, "..", "..");
const mainPy = path.join(rootDir, "main.py");

function candidateBinaryPaths() {
  const ext = process.platform === "win32" ? ".exe" : "";
  const custom = process.env.MX_DLP_BINARY_PATH;
  const vendorDir = path.join(
    rootDir,
    "vendor",
    `${process.platform}-${process.arch}`,
    `mx-dlp${ext}`,
  );

  return [custom, vendorDir].filter(Boolean);
}

function runBinary(binaryPath) {
  const result = spawnSync(binaryPath, process.argv.slice(2), {
    stdio: "inherit",
  });
  process.exit(result.status ?? 1);
}

function pythonCandidates() {
  if (process.platform === "win32") {
    return [
      { command: "py", baseArgs: ["-3"] },
      { command: "python", baseArgs: [] },
      { command: "python3", baseArgs: [] },
    ];
  }

  return [
    { command: "python3", baseArgs: [] },
    { command: "python", baseArgs: [] },
  ];
}

function resolvePython() {
  for (const candidate of pythonCandidates()) {
    const probe = spawnSync(candidate.command, [...candidate.baseArgs, "--version"], {
      stdio: "ignore",
    });

    if (probe.status === 0) {
      return candidate;
    }
  }

  return null;
}

for (const binaryPath of candidateBinaryPaths()) {
  if (binaryPath && fs.existsSync(binaryPath)) {
    runBinary(binaryPath);
  }
}

const python = resolvePython();

if (!python) {
  console.error("mx-dlp could not find a bundled binary or a Python 3 runtime.");
  console.error("Install Python 3, or use the standalone release binary for your OS.");
  process.exit(1);
}

const result = spawnSync(
  python.command,
  [...python.baseArgs, mainPy, ...process.argv.slice(2)],
  {
    stdio: "inherit",
  },
);

process.exit(result.status ?? 1);
