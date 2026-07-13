const { contextBridge, ipcRenderer } = require("electron");

contextBridge.exposeInMainWorld("zhuangleme", {
  getPlatform: () => ipcRenderer.invoke("get-platform"),
  openExternal: (url) => ipcRenderer.invoke("open-external", url),
  runInstall: (payload) => ipcRenderer.invoke("run-install", payload),
  cancelInstall: () => ipcRenderer.invoke("cancel-install"),
  onInstallLog: (cb) => {
    const listener = (_event, data) => cb(data);
    ipcRenderer.on("install-log", listener);
    return () => ipcRenderer.removeListener("install-log", listener);
  },
});
