/* Aegis Console client — setup + daily cockpit */
const logEl = document.getElementById("log");
const statusEl = document.getElementById("status");

function log(msg) {
  if (!logEl) return;
  logEl.textContent = typeof msg === "string" ? msg : JSON.stringify(msg, null, 2);
}

async function api(path, opts = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...opts,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || res.statusText);
  return data;
}

function pill(ok, label) {
  return `<span class="pill ${ok ? "ok" : "bad"}">${label}</span>`;
}

async function refreshStatus() {
  if (!statusEl) return;
  try {
    const s = await api("/api/status");
    const h = s.hosting || {};
    const st = s.stamps || {};
    statusEl.innerHTML = `
      <div><code>${s.root}</code></div>
      <div class="row" style="margin-top:0.6rem">
        ${pill(s.initialized, s.initialized ? "initialized" : "not init")}
        ${pill(!!s.solo, s.solo ? "solo" : "standard")}
        ${pill(!!h.dual_lane, h.dual_lane ? "dual-lane" : "single-lane")}
        ${pill(!!h.ready, h.ready ? "hosted-ready" : "not-ready")}
      </div>
      <p class="muted">profile=${s.profile} · lane=${s.lane}</p>
      <p class="muted">stamps: m=${st.materials} p=${st.plan} t=${st.test} c=${st.code}</p>
      <p class="muted">drive: ${(s.drive || []).join(" · ")}</p>
    `;
    const nextBox = document.getElementById("nextBox");
    if (nextBox && s.next) {
      nextBox.innerHTML = `
        <p><strong>[${s.next.stage}]</strong> 口令「${s.next.human}」</p>
        <p class="muted">${s.next.why || ""}</p>
        <p><code>${s.next.command}</code></p>
        <p class="muted">Agent: ${s.next.agent || "—"}</p>
      `;
    } else if (nextBox) {
      nextBox.textContent = "未初始化 — 先 setup";
    }
    const flowBox = document.getElementById("flowBox");
    if (flowBox) flowBox.textContent = s.flow || "(no flow)";
    const coh = document.getElementById("coherence");
    if (coh && s.coherence) {
      const g = (s.coherence.guides || []).slice(0, 4).map((x) => `<li>${x}</li>`).join("");
      const se = (s.coherence.sensors || []).slice(0, 4).map((x) => `<li>${x}</li>`).join("");
      coh.innerHTML = `<p>score=${Number(s.coherence.score || 0).toFixed(2)}</p>
        <p class="muted">guides</p><ul class="agents">${g || "<li>—</li>"}</ul>
        <p class="muted">sensors</p><ul class="agents">${se || "<li>—</li>"}</ul>`;
    }
    const denies = document.getElementById("denies");
    if (denies) {
      const list = s.denies || [];
      denies.innerHTML = list.length
        ? list.map((d) => `<li>${d}</li>`).join("")
        : "<li>(none)</li>";
    }
    const box = document.getElementById("stackChoices");
    if (box && Array.isArray(s.stacks)) {
      box.innerHTML = s.stacks
        .map(
          (st) =>
            `<label><input type="checkbox" name="stack" value="${st.id}" ${
              st.id === "fastapi" || st.id === "react-ts" ? "checked" : ""
            }/> ${st.label}</label>`,
        )
        .join(" ");
    }
  } catch (e) {
    statusEl.textContent = String(e);
  }
}

async function runSetup() {
  const mode = document.getElementById("mode")?.value || "solo";
  const profile = document.getElementById("profile")?.value || "fullstack";
  const stacks = [...document.querySelectorAll('input[name="stack"]:checked')].map(
    (el) => el.value,
  );
  log("running setup…");
  try {
    const out = await api("/api/setup", {
      method: "POST",
      body: JSON.stringify({ mode, profile, stacks, mcp: true }),
    });
    log(out.report || out);
    await refreshStatus();
  } catch (e) {
    log(String(e));
  }
}

async function enableMcp() {
  log("enabling MCP…");
  try {
    const out = await api("/api/mcp", { method: "POST", body: "{}" });
    log(out);
    await refreshStatus();
  } catch (e) {
    log(String(e));
  }
}

async function refreshCockpit() {
  log("loading cockpit…");
  try {
    const out = await api("/api/cockpit");
    log(out.text || out);
    await refreshStatus();
  } catch (e) {
    log(String(e));
  }
}

document.getElementById("btnSetup")?.addEventListener("click", runSetup);
document.getElementById("btnMcp")?.addEventListener("click", enableMcp);
document.getElementById("btnCockpit")?.addEventListener("click", refreshCockpit);
refreshStatus();
