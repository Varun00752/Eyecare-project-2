const net = require("net");
const { spawn, spawnSync } = require("child_process");
const path = require("path");
const fs = require("fs");

function findPython() {
  const venvWin = path.join(__dirname, ".venv", "Scripts", "python.exe");
  const venvUnix = path.join(__dirname, ".venv", "bin", "python");
  if (fs.existsSync(venvWin)) return venvWin;
  if (fs.existsSync(venvUnix)) return venvUnix;

  for (const cmd of ["python", "python3", "py"]) {
    const res = spawnSync(cmd, ["--version"], { stdio: "ignore" });
    if (res.status === 0) return cmd;
  }
  console.error("[EyeCare AI] Error: Python executable not found in PATH.");
  process.exit(1);
}

function isPortFree(port, host = "127.0.0.1") {
  return new Promise((resolve) => {
    const server = net.createServer();
    server.once("error", () => resolve(false));
    server.once("listening", () => {
      server.close(() => resolve(true));
    });
    server.listen(port, host);
  });
}

async function findAvailablePort(startPort) {
  let port = startPort;
  while (port < startPort + 100) {
    if (await isPortFree(port)) return port;
    port += 1;
  }
  return startPort;
}

async function main() {
  const requestedPort = parseInt(process.env.PORT || "5000", 10);
  const port = await findAvailablePort(requestedPort);
  if (port !== requestedPort) {
    console.log(`[EyeCare AI] Port ${requestedPort} is in use; using port ${port} instead.`);
  }

  const pythonCmd = findPython();
  console.log(`[EyeCare AI] Starting Flask server on http://127.0.0.1:${port} ...`);

  const child = spawn(pythonCmd, ["app.py"], {
    cwd: __dirname,
    stdio: "inherit",
    env: { ...process.env, PORT: String(port) },
  });

  const shutdown = (signal) => {
    if (!child.killed) {
      child.kill(signal);
    }
  };

  process.on("SIGINT", () => shutdown("SIGINT"));
  process.on("SIGTERM", () => shutdown("SIGTERM"));

  child.on("exit", (code) => {
    process.exit(code ?? 0);
  });
}

main().catch((err) => {
  console.error("[EyeCare AI] Failed to start:", err);
  process.exit(1);
});
