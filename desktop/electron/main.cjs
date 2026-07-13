const { app, BrowserWindow, ipcMain, shell } = require("electron");
const path = require("path");
const fs = require("fs");
const os = require("os");
const { spawn } = require("child_process");

const isDev = !app.isPackaged;
let mainWindow = null;
let runningChild = null;

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1180,
    height: 800,
    minWidth: 960,
    minHeight: 640,
    title: "装了吗 — 今天你装了吗？",
    backgroundColor: "#fff8f0",
    webPreferences: {
      preload: path.join(__dirname, "preload.cjs"),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: false,
    },
  });

  if (isDev) {
    mainWindow.loadURL(process.env.VITE_DEV_SERVER_URL || "http://127.0.0.1:5174");
  } else {
    mainWindow.loadFile(path.join(__dirname, "../dist/index.html"));
  }
}

app.whenReady().then(() => {
  createWindow();
  app.on("activate", () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
});

app.on("window-all-closed", () => {
  if (process.platform !== "darwin") app.quit();
});

ipcMain.handle("get-platform", () => {
  const p = process.platform;
  if (p === "win32") return "windows";
  if (p === "darwin") return "macos";
  return "linux";
});

ipcMain.handle("open-external", async (_e, url) => {
  await shell.openExternal(url);
  return true;
});

ipcMain.handle("run-install", async (event, payload) => {
  const { script, scriptType, elevate } = payload || {};
  if (!script || !String(script).trim()) {
    return { ok: false, error: "没有可执行的安装脚本（可能是官方下载型软件）" };
  }
  if (runningChild) {
    return { ok: false, error: "已有安装任务在进行中" };
  }

  const send = (channel, data) => {
    if (mainWindow && !mainWindow.isDestroyed()) {
      mainWindow.webContents.send(channel, data);
    }
  };

  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "zhuangleme-"));
  const isWin = process.platform === "win32";
  const usePwsh = scriptType === "powershell" || (isWin && scriptType !== "bash");
  const scriptPath = path.join(tmpDir, usePwsh ? "install.ps1" : "install.sh");
  fs.writeFileSync(scriptPath, script, "utf8");

  return await new Promise((resolve) => {
    let code = 0;
    try {
      if (usePwsh) {
        const args = [
          "-NoProfile",
          "-ExecutionPolicy",
          "Bypass",
          "-File",
          scriptPath,
        ];
        // 提权：用 PowerShell Start-Process -Verb RunAs 再跑脚本（会弹 UAC）
        if (elevate) {
          const elevated = `
$p = Start-Process powershell -Verb RunAs -Wait -PassThru -ArgumentList @('-NoProfile','-ExecutionPolicy','Bypass','-File','${scriptPath.replace(/'/g, "''")}')
exit $p.ExitCode
`;
          const elevPath = path.join(tmpDir, "elevate.ps1");
          fs.writeFileSync(elevPath, elevated, "utf8");
          runningChild = spawn("powershell.exe", ["-NoProfile", "-ExecutionPolicy", "Bypass", "-File", elevPath], {
            windowsHide: true,
          });
        } else {
          runningChild = spawn("powershell.exe", args, { windowsHide: true });
        }
      } else {
        fs.chmodSync(scriptPath, 0o755);
        if (elevate) {
          runningChild = spawn("sudo", ["-n", "bash", scriptPath], {});
        } else {
          runningChild = spawn("bash", [scriptPath], {});
        }
      }
    } catch (err) {
      send("install-log", { type: "error", text: String(err) });
      runningChild = null;
      resolve({ ok: false, error: String(err) });
      return;
    }

    send("install-log", { type: "info", text: `开始执行：${scriptPath}` });

    runningChild.stdout.on("data", (buf) => {
      send("install-log", { type: "stdout", text: buf.toString() });
    });
    runningChild.stderr.on("data", (buf) => {
      send("install-log", { type: "stderr", text: buf.toString() });
    });
    runningChild.on("error", (err) => {
      send("install-log", { type: "error", text: String(err) });
      code = 1;
    });
    runningChild.on("close", (exitCode) => {
      code = exitCode ?? 1;
      runningChild = null;
      send("install-log", {
        type: "done",
        text: code === 0 ? "安装脚本执行完成 ✅" : `安装脚本退出码 ${code}`,
        code,
      });
      resolve({ ok: code === 0, code });
    });
  });
});

ipcMain.handle("cancel-install", async () => {
  if (runningChild) {
    runningChild.kill();
    runningChild = null;
    return { ok: true };
  }
  return { ok: false };
});
