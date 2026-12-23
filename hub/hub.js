/**
 * Game Studio — Ultra-Minimal Launcher + Name-Only Visitor Tracking (Supabase Cloud)
 */

const FALLBACK_REGISTRY = {
  games: [
    {
      id: "crispy-squishy",
      title: "數位脆皮捏捏工坊",
      description: "6 款 3D 脆皮捏捏與雙耳 ASMR",
      status: "playable",
      thumbnail: "./hub/thumbs/crispy-squishy.jpg",
      devUrl: "./games/crispy-squishy/web/index.html",
      standaloneUrl: "./games/crispy-squishy/web/index.html",
    },
    {
      id: "slime-lab",
      title: "3D 物理史萊姆工坊",
      description: "擬真光學折射、日夜光影與 3D 軟體形變",
      status: "playable",
      thumbnail: "./hub/thumbs/slime-lab.jpg",
      devUrl: "./games/slime-lab/index.html",
      standaloneUrl: "./games/slime-lab/index.html",
    },
    {
      id: "snake-odyssey",
      title: "Snake Odyssey 貪食蛇奧德賽",
      description: "10 大奇幻關卡、魔王雙階段像素愛心戰、支援手機滑動與離線單檔遊玩",
      status: "playable",
      thumbnail: "./hub/thumbs/snake-odyssey.jpg",
      devUrl: "./games/snake-odyssey/index.html",
      standaloneUrl: "./games/snake-odyssey/snake_odyssey.html",
    },
  ],
};

const STORAGE_ACCOUNT_KEY = "gamehub_current_account_v1";
const STORAGE_VISITORS_KEY = "gamehub_visitors_v1";
const STORAGE_PROMPTED_KEY = "gamehub_account_prompted_v1";

const CLOUD_CONFIG = {
  url: "https://nwehlughjcbyoazvtqwq.supabase.co",
  key: "sb_publishable_xm_j0jYurD5RyRdvC3DEyw_tWQHhfRv",
};

const gridEl = document.getElementById("games-grid");
const viewsBadge = document.getElementById("views-badge");
const toastEl = document.getElementById("hub-toast");
const accountModal = document.getElementById("account-modal");
const adminModal = document.getElementById("admin-modal");
const accountLabel = document.getElementById("account-label");

let allGames = [];
let isLocalDevServer = false;
let hasLocalApi = false;
let adminUnlocked = false;
let unlockedPin = "";
let cachedVisitors = [];

function showToast(msg) {
  toastEl.textContent = msg;
  toastEl.classList.add("show");
  clearTimeout(showToast._t);
  showToast._t = setTimeout(() => toastEl.classList.remove("show"), 1800);
}

function buildSupabaseHeaders(extra = {}) {
  return { apikey: CLOUD_CONFIG.key, "Content-Type": "application/json", ...extra };
}

function detectDeviceLabel() {
  const ua = navigator.userAgent || "";
  let os = "Other";
  if (/iPhone|iPad|iPod/i.test(ua)) os = "iOS";
  else if (/Android/i.test(ua)) os = "Android";
  else if (/Mac OS X|Macintosh/i.test(ua)) os = "macOS";
  else if (/Windows/i.test(ua)) os = "Windows";
  else if (/Linux/i.test(ua)) os = "Linux";

  let br = "Browser";
  if (/Edg\//i.test(ua)) br = "Edge";
  else if (/Chrome\//i.test(ua) && !/Edg\//i.test(ua)) br = "Chrome";
  else if (/Safari\//i.test(ua) && !/Chrome\//i.test(ua)) br = "Safari";
  else if (/Firefox\//i.test(ua)) br = "Firefox";
  return `${os} / ${br}`;
}

function nowFormatted() {
  const d = new Date();
  const pad = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`;
}

function getCurrentAccount() {
  try {
    const raw = localStorage.getItem(STORAGE_ACCOUNT_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch (_) {
    return null;
  }
}

function setCurrentAccount(name) {
  const acc = { account: name, email: "" };
  try {
    localStorage.setItem(STORAGE_ACCOUNT_KEY, JSON.stringify(acc));
  } catch (_) {}
  accountLabel.textContent = name || "登入";
  return acc;
}

function getLocalVisitors() {
  try {
    return JSON.parse(localStorage.getItem(STORAGE_VISITORS_KEY) || "[]");
  } catch (_) {
    return [];
  }
}

function saveLocalVisitors(rows) {
  try {
    localStorage.setItem(STORAGE_VISITORS_KEY, JSON.stringify(rows.slice(0, 500)));
  } catch (_) {}
}

function upsertVisitorRow(rows, entry) {
  const idx = rows.findIndex((r) => r.account === entry.account);
  if (idx >= 0) {
    rows[idx].visits = Number(rows[idx].visits || 1) + 1;
    rows[idx].lastSeen = entry.lastSeen;
    rows[idx].device = entry.device || rows[idx].device;
    if (entry.lastGame) rows[idx].lastGame = entry.lastGame;
  } else {
    rows.unshift({
      account: entry.account,
      device: entry.device,
      lastGame: entry.lastGame || "首頁瀏覽",
      visits: 1,
      lastSeen: entry.lastSeen,
    });
  }
  rows.sort((a, b) => String(b.lastSeen || "").localeCompare(String(a.lastSeen || "")));
  return rows;
}

async function refreshSiteStatsBadge() {
  if (!viewsBadge) return;
  try {
    const r = await fetch(`${CLOUD_CONFIG.url}/rest/v1/rpc/get_site_stats`, {
      method: "POST",
      headers: buildSupabaseHeaders(),
      body: "{}",
    });
    if (r.ok) {
      const rows = await r.json();
      const stat = Array.isArray(rows) ? rows[0] : rows;
      if (stat && typeof stat.total_views !== "undefined") {
        viewsBadge.textContent = `👁️ 瀏覽 ${Number(stat.total_views).toLocaleString()} 次`;
        return;
      }
    }
  } catch (_) {}
  const localTotal = getLocalVisitors().reduce((s, r) => s + Number(r.visits || 1), 0);
  viewsBadge.textContent = `👁️ 瀏覽 ${localTotal} 次`;
}

async function recordVisitorActivity(lastGame = "首頁瀏覽") {
  let acc = getCurrentAccount();
  if (!acc || !acc.account) {
    acc = setCurrentAccount("訪客-" + String(Math.floor(1000 + Math.random() * 9000)));
  }
  const entry = {
    account: acc.account,
    email: "",
    device: detectDeviceLabel(),
    lastGame,
    lastSeen: nowFormatted(),
  };

  saveLocalVisitors(upsertVisitorRow(getLocalVisitors(), entry));

  if (hasLocalApi) {
    try {
      await fetch("/api/visitors", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(entry),
      });
    } catch (_) {}
  }

  try {
    await fetch(`${CLOUD_CONFIG.url}/rest/v1/gamehub_visitors`, {
      method: "POST",
      keepalive: true,
      headers: buildSupabaseHeaders({ Prefer: "return=minimal" }),
      body: JSON.stringify({
        account: entry.account,
        email: "",
        device: entry.device,
        last_game: entry.lastGame,
        visited_at: new Date().toISOString(),
      }),
    });
  } catch (_) {}

  refreshSiteStatsBadge();
}

async function fetchAllVisitors() {
  if (unlockedPin) {
    try {
      const r = await fetch(`${CLOUD_CONFIG.url}/rest/v1/rpc/admin_list_visitors`, {
        method: "POST",
        headers: buildSupabaseHeaders(),
        body: JSON.stringify({ pin_input: unlockedPin }),
      });
      if (r.ok) {
        const raw = await r.json();
        const agg = new Map();
        const pad = (n) => String(n).padStart(2, "0");
        for (const item of raw) {
          const k = String(item.account || "").trim();
          const d = item.visited_at ? new Date(item.visited_at) : null;
          const ts = d && !isNaN(d)
            ? `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`
            : String(item.visited_at || "").slice(0, 19);
          if (!agg.has(k)) {
            agg.set(k, {
              account: k,
              device: item.device || "",
              lastGame: item.last_game || "首頁瀏覽",
              visits: 1,
              lastSeen: ts,
            });
          } else {
            agg.get(k).visits++;
          }
        }
        return { source: "☁️ Supabase 雲端", rows: [...agg.values()] };
      }
    } catch (_) {}
  }

  if (hasLocalApi) {
    try {
      const r = await fetch("/api/visitors", { cache: "no-store" });
      if (r.ok) {
        const data = await r.json();
        return { source: "🟢 本機", rows: data.visitors || [] };
      }
    } catch (_) {}
  }

  return { source: "💾 瀏覽器", rows: getLocalVisitors() };
}

function escapeHtml(s) {
  return String(s || "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

function renderAdminTable() {
  const q = (document.getElementById("admin-search").value || "").trim().toLowerCase();
  const filtered = cachedVisitors.filter((r) => {
    if (!q) return true;
    return `${r.account} ${r.device} ${r.lastGame}`.toLowerCase().includes(q);
  });

  document.getElementById("kpi-users").textContent = String(cachedVisitors.length);
  document.getElementById("kpi-visits").textContent = String(
    cachedVisitors.reduce((sum, r) => sum + Number(r.visits || 1), 0)
  );

  const tbody = document.getElementById("visitors-tbody");
  if (filtered.length === 0) {
    tbody.innerHTML = `<tr><td colspan="5" style="text-align:center;color:var(--muted);padding:20px;">尚無造訪紀錄</td></tr>`;
    return;
  }
  tbody.innerHTML = filtered
    .map(
      (r) => `
      <tr>
        <td><strong>${escapeHtml(r.account)}</strong></td>
        <td>${escapeHtml(r.device || "—")}</td>
        <td>${escapeHtml(r.lastGame || "首頁瀏覽")}</td>
        <td>${Number(r.visits || 1)}</td>
        <td>${escapeHtml(r.lastSeen || "—")}</td>
      </tr>`
    )
    .join("");
}

async function refreshAdminDashboard() {
  const { source, rows } = await fetchAllVisitors();
  cachedVisitors = rows;
  document.getElementById("kpi-source").textContent = source;
  renderAdminTable();
}

async function detectRuntimeMode() {
  if (location.protocol === "file:") return;
  if (location.hostname === "127.0.0.1" || location.hostname === "localhost") {
    try {
      const rApi = await fetch("/api/visitors", { cache: "no-store" });
      if (rApi.ok) hasLocalApi = true;
    } catch (_) {}
    try {
      const r = await fetch("./games/crispy-squishy/node_modules/three/package.json", { method: "HEAD" });
      if (r.ok) isLocalDevServer = true;
    } catch (_) {}
  }
}

async function loadRegistry() {
  if (location.protocol === "file:") {
    allGames = FALLBACK_REGISTRY.games;
    return;
  }
  try {
    const res = await fetch(`./hub/games.json?t=${Date.now()}`, { cache: "no-store" });
    const data = await res.json();
    allGames = data.games || FALLBACK_REGISTRY.games;
  } catch (_) {
    allGames = FALLBACK_REGISTRY.games;
  }
}

function renderGames() {
  gridEl.innerHTML = "";
  for (const g of allGames) {
    const isSoon = g.status === "coming-soon";
    const card = document.createElement("article");
    card.className = "game-card";

    if (isSoon) {
      card.innerHTML = `
        <div class="card-cover coming-soon-cover" style="background: ${g.accentGradient || "linear-gradient(135deg,#333,#666)"}">
          <div class="cs-emoji">${g.icon || "✨"}</div>
          <span class="cs-ribbon">COMING SOON</span>
        </div>
        <div class="card-body">
          <h2 class="card-title">${g.title}</h2>
          <p class="card-desc">${g.description || ""}</p>
          <div class="card-actions">
            <button class="btn-coming-soon" type="button">即將推出</button>
          </div>
        </div>
      `;
      card.querySelector(".btn-coming-soon").addEventListener("click", () => {
        showToast(`✨「${g.title}」敬請期待`);
      });
    } else {
      const launchUrl = isLocalDevServer && g.devUrl ? g.devUrl : (g.standaloneUrl || g.devUrl);
      card.innerHTML = `
        <div class="card-cover">
          <img src="${g.thumbnail}" alt="${g.title}" />
        </div>
        <div class="card-body">
          <h2 class="card-title">${g.title}</h2>
          <p class="card-desc">${g.description || ""}</p>
          <div class="card-actions">
            <a class="btn-play" href="${launchUrl}">▶ 開始遊玩</a>
          </div>
        </div>
      `;
      card.querySelector(".btn-play").addEventListener("click", (e) => {
        if (!hasValidNickname(getCurrentAccount())) {
          e.preventDefault();
          openAccountModal(true);
          return;
        }
        recordVisitorActivity(g.title);
      });
    }
    gridEl.appendChild(card);
  }
}

// Mandatory Name-Only Account Modal
const closeAccountBtn = document.getElementById("close-account");
const inputAccountEl = document.getElementById("input-account");

function hasValidNickname(acc) {
  const name = String(acc?.account || "").trim();
  return name.length > 0 && !name.startsWith("訪客-");
}

function openAccountModal(mandatory = false) {
  const cur = getCurrentAccount();
  inputAccountEl.value = hasValidNickname(cur) ? cur.account : "";
  closeAccountBtn.classList.toggle("hidden", mandatory || !hasValidNickname(cur));
  accountModal.classList.remove("hidden");
  setTimeout(() => inputAccountEl.focus(), 30);
}

document.getElementById("btn-account").addEventListener("click", () => {
  openAccountModal(!hasValidNickname(getCurrentAccount()));
});
closeAccountBtn.addEventListener("click", () => {
  if (hasValidNickname(getCurrentAccount())) accountModal.classList.add("hidden");
});
accountModal.addEventListener("click", (e) => {
  if (e.target === accountModal && hasValidNickname(getCurrentAccount())) {
    accountModal.classList.add("hidden");
  }
});

document.getElementById("account-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const name = inputAccountEl.value.trim();
  if (!name) {
    inputAccountEl.focus();
    return;
  }
  setCurrentAccount(name);
  closeAccountBtn.classList.remove("hidden");
  accountModal.classList.add("hidden");
  await recordVisitorActivity("名稱登入");
  showToast(`👋 歡迎，${name}`);
});

// Admin Dashboard Modal
document.getElementById("btn-admin").addEventListener("click", () => {
  adminModal.classList.remove("hidden");
  document.getElementById("pin-error").classList.add("hidden");
  if (adminUnlocked) {
    document.getElementById("admin-pin-gate").classList.add("hidden");
    document.getElementById("admin-content").classList.remove("hidden");
    refreshAdminDashboard();
  } else {
    document.getElementById("input-pin").value = "";
    document.getElementById("input-pin").focus();
  }
});
document.getElementById("close-admin").addEventListener("click", () => adminModal.classList.add("hidden"));
adminModal.addEventListener("click", (e) => {
  if (e.target === adminModal) adminModal.classList.add("hidden");
});

document.getElementById("pin-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const val = document.getElementById("input-pin").value.trim();
  const errEl = document.getElementById("pin-error");
  if (!val) {
    errEl.classList.remove("hidden");
    return;
  }
  errEl.classList.add("hidden");
  try {
    const r = await fetch(`${CLOUD_CONFIG.url}/rest/v1/rpc/admin_list_visitors`, {
      method: "POST",
      headers: buildSupabaseHeaders(),
      body: JSON.stringify({ pin_input: val }),
    });
    if (r.ok) {
      adminUnlocked = true;
      unlockedPin = val;
      document.getElementById("admin-pin-gate").classList.add("hidden");
      document.getElementById("admin-content").classList.remove("hidden");
      await refreshAdminDashboard();
      return;
    }
  } catch (_) {}
  errEl.classList.remove("hidden");
});

document.getElementById("admin-search").addEventListener("input", renderAdminTable);
document.getElementById("btn-refresh-visitors").addEventListener("click", refreshAdminDashboard);

document.getElementById("btn-export-csv").addEventListener("click", () => {
  const header = "名稱,裝置,最後遊玩,次數,最後造訪時間\n";
  const body = cachedVisitors
    .map((r) => [r.account, r.device, r.lastGame, r.visits, r.lastSeen].map((x) => `"${String(x || "").replace(/"/g, '""')}"`).join(","))
    .join("\n");
  const blob = new Blob(["\ufeff" + header + body], { type: "text/csv;charset=utf-8;" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "gamehub_visitors.csv";
  a.click();
  showToast("⬇ 已匯出 CSV");
});

document.getElementById("btn-clear-visitors").addEventListener("click", async () => {
  saveLocalVisitors([]);
  if (hasLocalApi) {
    try {
      await fetch("/api/visitors/clear", { method: "POST" });
    } catch (_) {}
  }
  if (unlockedPin) {
    try {
      await fetch(`${CLOUD_CONFIG.url}/rest/v1/rpc/admin_clear_visitors`, {
        method: "POST",
        headers: buildSupabaseHeaders(),
        body: JSON.stringify({ pin_input: unlockedPin }),
      });
    } catch (_) {}
  }
  await refreshAdminDashboard();
  refreshSiteStatsBadge();
  showToast("🗑 已清空紀錄");
});

(async () => {
  // Instant first paint using built-in registry (zero blank-screen delay!)
  allGames = FALLBACK_REGISTRY.games;
  renderGames();

  const cur = getCurrentAccount();
  if (hasValidNickname(cur)) {
    accountLabel.textContent = cur.account;
  } else {
    accountLabel.textContent = "登入";
    openAccountModal(true);
  }

  await detectRuntimeMode();
  await loadRegistry();
  renderGames();

  if (hasValidNickname(cur)) {
    recordVisitorActivity("首頁瀏覽");
  } else {
    refreshSiteStatsBadge();
  }
})();
