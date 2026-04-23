const fs = require("node:fs");
const path = require("node:path");

const rootDir = path.resolve(__dirname, "..", "..");
const packageJson = JSON.parse(
  fs.readFileSync(path.join(rootDir, "package.json"), "utf8"),
);
const initPy = fs.readFileSync(path.join(rootDir, "mxdlp", "__init__.py"), "utf8");

const match = initPy.match(/__version__\s*=\s*"([^"]+)"/);

if (!match) {
  console.error("Unable to find __version__ in mxdlp/__init__.py");
  process.exit(1);
}

const pythonVersion = match[1];

if (packageJson.version !== pythonVersion) {
  console.error(
    `Version mismatch: package.json=${packageJson.version}, mxdlp=${pythonVersion}`,
  );
  process.exit(1);
}

console.log(`mx-dlp version check passed: ${pythonVersion}`);
