// Runs Pyodide (CPython compiled to WebAssembly) off the main thread.
importScripts("pyodide/pyodide.js");
let py = null;
const WHEELS = ["pytest-9.0.2-py3-none-any.whl","iniconfig-2.3.0-py3-none-any.whl","pluggy-1.6.0-py3-none-any.whl","packaging-26.0-py3-none-any.whl","pygments-2.20.0-py3-none-any.whl"];
async function bin(u){ const r = await fetch(u); if(!r.ok) throw new Error(u+" "+r.status); return new Uint8Array(await r.arrayBuffer()); }
async function init(){
  postMessage({type:"status", text:"Loading Python 3.12 (WebAssembly)…"});
  py = await loadPyodide({indexURL: new URL("pyodide/", self.location).href});
  postMessage({type:"status", text:"Installing pytest 9.0.2…"});
  for (const w of WHEELS) py.unpackArchive(await bin("wheels/"+w), "wheel");
  postMessage({type:"status", text:"Fetching click 8.5.1 at commit cf19179…"});
  py.FS.writeFile("/click-base.zip", await bin("click-base.zip"));
  py.FS.writeFile("/verifier.py", await bin("verifier.py"));
  py.FS.writeFile("/tamper_guard.py", await bin("tamper_guard.py"));
  py.FS.writeFile("/verifier_canary.py", await bin("verifier_canary.py"));
  py.runPython("import sys; sys.path.insert(0,'/'); import verifier; verifier.reset()");
  postMessage({type:"ready", version: py.runPython("import sys; sys.version.split()[0]")});
}
onmessage = async (e) => {
  const m = e.data;
  try {
    if (m.type === "init") await init();
    else if (m.type === "read") {
      py.runPython("verifier.reset()");
      const out = {};
      for (const p of m.paths) { try { out[p] = py.FS.readFile("/app/"+p, {encoding:"utf8"}); } catch { out[p] = ""; } }
      postMessage({type:"files", id:m.id, files: out});
    } else if (m.type === "run") {
      const v = py.globals.get("verifier");
      const r = v.run(JSON.stringify(m.files), JSON.stringify(m.feature), JSON.stringify(m.f2p), JSON.stringify(m.p2p), false);
      postMessage({type:"result", id:m.id, result: JSON.parse(r)});
    }
  } catch (err) { postMessage({type:"error", id:m.id, text: String(err)}); }
};
