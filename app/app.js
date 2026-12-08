const $ = (s) => document.querySelector(s);
const esc = (s) => String(s).replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
let TASKS = [], cur = null, tab = "instruction", ready = false, busy = false, edits = {}, editFile = null, baseCache = {};
const worker = new Worker("worker.js");
let seq = 0; const pending = {};
function call(msg){ return new Promise((res, rej) => { const id = ++seq; pending[id] = {res, rej}; worker.postMessage({...msg, id}); }); }
worker.onmessage = (e) => {
  const m = e.data;
  if (m.type === "status") { $("#pystatus").innerHTML = '<span class="spinner"></span>' + esc(m.text); }
  else if (m.type === "ready") { ready = true; $("#pystatus").textContent = "● Python " + m.version + " + pytest ready"; $("#pystatus").className = "status ready"; setButtons(); }
  else if (m.type === "error" && !m.id) { $("#pystatus").textContent = "Python failed to load: " + m.text; }
  else if (pending[m.id]) { const p = pending[m.id]; delete pending[m.id]; m.type === "error" ? p.rej(new Error(m.text)) : p.res(m); }
};
worker.postMessage({type: "init"});

function setButtons(){ for (const b of ["#btn-nop","#btn-oracle","#btn-edit","#btn-run-edit"]) $(b).disabled = !ready || busy || !cur; }
const short = (n) => n.replace(/^click-/, "").replace(/-cf19179$/, "").replace(/-/g, " ");

function mdLite(s){
  // tiny markdown: code fences, headings, inline code, bold, lists
  const parts = s.split(/```[a-z]*\n?/); let out = "";
  parts.forEach((p, i) => {
    if (i % 2) { out += "<pre><code>" + esc(p) + "</code></pre>"; return; }
    out += esc(p).split(/\n\n+/).map(b => {
      b = b.replace(/`([^`]+)`/g, "<code>$1</code>").replace(/\*\*([^*]+)\*\*/g, "<b>$1</b>");
      if (/^#{1,6} /.test(b)) return "<h3>" + b.replace(/^#+ /, "") + "</h3>";
      if (/^\s*([-*]|\d+\.) /m.test(b) && b.split("\n").every(l => /^\s*([-*]|\d+\.) |^\s{2,}/.test(l)))
        return "<ul>" + b.split("\n").map(l => l.replace(/^\s*([-*]|\d+\.) /, "")).map(l => "<li>" + l + "</li>").join("") + "</ul>";
      return "<p>" + b.replace(/\n/g, "<br>") + "</p>";
    }).join("");
  });
  return '<div class="md">' + out + "</div>";
}
function diffHtml(p){ return "<pre>" + p.split("\n").map(l => { const e = esc(l);
  if (l.startsWith("+") && !l.startsWith("+++")) return '<span class="add">' + e + "</span>";
  if (l.startsWith("-") && !l.startsWith("---")) return '<span class="del">' + e + "</span>";
  if (l.startsWith("@@")) return '<span class="hunk">' + e + "</span>"; return e; }).join("\n") + "</pre>"; }

function renderList(){
  $("#tasklist").innerHTML = TASKS.map((t, i) => `<button class="titem ${t === cur ? "on" : ""}" data-i="${i}"><b>${esc(short(t.name))}</b><small>seed ${t.seed} · ${esc(t.metadata.subsystem)} · ${t.f2p.length} hidden tests</small></button>`).join("");
  document.querySelectorAll(".titem").forEach(b => b.onclick = () => select(TASKS[+b.dataset.i]));
}
function select(t){
  cur = t; edits = {}; editFile = null; $("#editor").hidden = true; $("#result").innerHTML = "";
  renderList();
  const m = t.metadata;
  $("#taskhead").innerHTML = `<div class="card taskhead"><h2>${esc(short(t.name))}</h2><div>${esc(t.description)}</div>
   <div class="chips"><span class="chip">change: ${esc(m.change_kind)}</span><span class="chip">difficulty: ${esc(m.difficulty)}</span><span class="chip">subsystem: ${esc(m.subsystem)}</span>
   <span class="chip">readiness ${m.readiness_score}</span><span class="chip">mutation score ${m.mutation_score}</span><span class="chip">${t.f2p.length} fail→pass tests</span><span class="chip">${t.p2p_count.toLocaleString()} pass→pass tests</span><span class="chip">manual fixes: ${m.manual_fixes}</span><span class="chip">seed ${t.seed}</span></div></div>`;
  renderTab(); setButtons();
}
function renderTab(){
  document.querySelectorAll("#tabs button").forEach(b => b.classList.toggle("on", b.dataset.tab === tab));
  const t = cur; let h = "";
  if (tab === "instruction") h = mdLite(t.instruction);
  else if (tab === "solution") h = `<p class="muted">Written by the factory's reference-implementation loop inside Docker. Files changed: ${t.changed.map(esc).join(", ")}</p>` + diffHtml(t.patch);
  else if (tab === "tests") h = Object.entries(t.feature_tests).map(([p, c]) => `<p class="muted">${esc(p)} (hidden from the agent; copied in only at grading time)</p><pre>${esc(c)}</pre>`).join("");
  else if (tab === "evidence") {
    const runs = Object.entries(t.harbor || {});
    h = runs.length ? `<p class="muted">Recorded <code>harbor run</code> results (judges' exact commands, Docker) for this task:</p><table><tr><th>Run</th><th>Agent</th><th>Reward</th></tr>` +
      runs.map(([k, v]) => `<tr><td>${esc(k)}</td><td>${k.startsWith("nop") ? "nop (changes nothing)" : "oracle (reference solution)"}</td><td class="${(k.startsWith("nop") ? v === 0 : v === 1) ? "pass" : "fail"}">${v}</td></tr>`).join("") + "</table>"
      : `<p>All gates passed in the seed-11 run: harbor lint clean, nop [0.0, 0.0, 0.0], oracle [1.0, 1.0, 1.0]. See <a href="https://github.com/Anulalpsynx/lmc-calibrai/blob/main/evidence/report-seed11.md" target="_blank">report-seed11.md</a>.</p>`;
  }
  $("#tabbody").innerHTML = h;
}
document.querySelectorAll("#tabs button").forEach(b => b.onclick = () => { tab = b.dataset.tab; renderTab(); });

async function verify(files, label){
  busy = true; setButtons();
  const t0 = performance.now();
  $("#result").innerHTML = `<p><span class="spinner"></span>Running ${esc(label)}: ${cur.f2p.length} hidden tests + ${cur.p2p_browser.length.toLocaleString()} existing click tests…</p>`;
  try {
    const { result: r } = await call({type: "run", files, feature: cur.feature_tests, f2p: cur.f2p, p2p: cur.p2p_browser});
    const ok = r.reward === 1, f2pPass = Object.values(r.f2p).filter(v => v === "passed").length;
    $("#result").innerHTML = `<div class="reward ${ok ? "ok" : "bad"}"><div class="big">${r.reward.toFixed(1)}</div><div><b>${esc(label)}</b><br>
      Hidden tests passed: ${f2pPass}/${cur.f2p.length} · Existing click tests broken: ${r.p2p_failed_count}/${r.p2p_total.toLocaleString()} · ${((performance.now() - t0) / 1000).toFixed(1)} s</div></div>
      <table><tr><th>Hidden test (fail → pass)</th><th>Outcome</th></tr>${Object.entries(r.f2p).map(([k, v]) => `<tr><td>${esc(k.split("::")[1])}</td><td class="${v === "passed" ? "pass" : "fail"}">${esc(v)}</td></tr>`).join("")}</table>
      ${r.p2p_failed.length ? `<p class="muted">Broken existing tests (first ${r.p2p_failed.length}): ${r.p2p_failed.map(esc).join(", ")}</p>` : ""}
      <details><summary>pytest output</summary><pre>${esc(r.log)}</pre></details>`;
  } catch (e) { $("#result").innerHTML = `<p class="muted">Run failed: ${esc(e.message)}</p>`; }
  busy = false; setButtons();
}
$("#btn-nop").onclick = () => verify({}, "Untouched click 8.5.1 (nop agent)");
$("#btn-oracle").onclick = () => verify(cur.solved_files, "Reference solution (oracle agent)");
async function openEditor(){
  if (!baseCache[cur.name]) baseCache[cur.name] = (await call({type: "read", paths: cur.changed})).files;
  for (const f of cur.changed) if (!(f in edits)) edits[f] = baseCache[cur.name][f];
  editFile = editFile || cur.changed[0];
  $("#editor").hidden = false; drawEditor();
}
function drawEditor(){
  $("#filetabs").innerHTML = cur.changed.map(f => `<button class="${f === editFile ? "on" : ""}" data-f="${esc(f)}">${esc(f)}</button>`).join("");
  document.querySelectorAll("#filetabs button").forEach(b => b.onclick = () => { edits[editFile] = $("#code").value; editFile = b.dataset.f; drawEditor(); });
  $("#code").value = edits[editFile];
}
$("#btn-edit").onclick = openEditor;
$("#btn-run-edit").onclick = () => { edits[editFile] = $("#code").value; verify({...edits}, "Your code"); };
$("#btn-load-ref").onclick = () => { edits = {...cur.solved_files}; drawEditor(); };
$("#btn-load-base").onclick = () => { edits = {...baseCache[cur.name]}; drawEditor(); };

fetch("tasks.json").then(r => r.json()).then(ts => { TASKS = ts; $("#p2pn").textContent = ts[0].p2p_browser.length.toLocaleString(); select(TASKS[0]); });
