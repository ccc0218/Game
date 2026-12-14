/**
 * Game Studio Hub — Dynamic Multi-Game Launcher + Visitor Account Analytics & Admin Panel
 * Supports:
 *  1) Local Dev Server (`python server.py` -> live devUrl + `/api/visitors` JSON persistence)
 *  2) GitHub Pages (`https://ccc0218.github.io/Game/` -> standaloneUrl + localStorage + optional Supabase cloud sync)
 *  3) Offline file:// double-click (embedded fallback registry + localStorage)
 */

const FALLBACK_REGISTRY = {
  games: [
    {
      id: "crispy-squishy",
      title: "數位脆皮捏捏工坊",
      subtitle: "6 款 3D 物理 ASMR",
      description: "蛋糕、馬卡龍、糖葫蘆、甜甜圈、蜂巢、雪糕，全 3D 脆裂與柔體揉捏。",
      version: "v2.0",
      status: "playable",
      category: "3D ASMR",
      tags: ["Three.js", "ASMR", "6 款"],
      thumbnail: "./hub/thumbs/crispy-squishy.jpg",
      devUrl: "./games/crispy-squishy/web/index.html",
      standaloneUrl: "./games/crispy-squishy/share/數位脆皮捏捏工坊.html",
      shareDownloadName: "數位脆皮捏捏工坊.html",
      repoPath: "games/crispy-squishy",
      updatedAt: "2026-12-14",
    },
    {
      id: "neon-snake-rpg",
      title: "霓虹貪吃蛇 RPG",
      subtitle: "即將推出",
      description: "經典貪吃蛇進化版，加入技能樹、Boss 戰與霓虹粒子特效。",
      version: "開發中",
      status: "coming-soon",
      category: "街機動作",
      tags: ["即將推出", "動作", "霓虹"],
      icon: "🐍",
      accentGradient: "linear-gradient(135deg, #1b2845 0%, #274060 55%, #00c49a 100%)",
      repoPath: "games/neon-snake-rpg",
      updatedAt: "Soon",
    },
    {
      id: "slime-lab",
      title: "物理史萊姆工坊",
      subtitle: "即將推出",
      description: "高擬真流體拉絲、氣泡爆破與客製亮片調色紓壓實驗室。",
      version: "企劃中",
      status: "coming-soon",
      category: "3D ASMR",
      tags: ["即將推出", "流體", "ASMR"],
      icon: "🧪",
      accentGradient: "linear-gradient(135deg, #4b2354 0%, #9b4dca 55%, #ff85b3 100%)",
      repoPath: "games/slime-lab",
      updatedAt: "Soon",
    },
  ],
};

const STORAGE_ACCOUNT_KEY = "gamehub_current_account_v1";
const STORAGE_VISITORS_KEY = "gamehub_visitors_v1";
const STORAGE_CLOUD_KEY = "gamehub_supabase_cfg_v1";
const STORAGE_PROMPTED_KEY = "gamehub_account_prompted_v1";
const ADMIN_PIN = "0218";

// Default cloud database (Supabase Publishable Key — safe for public frontend; reads are PIN-gated via RPC)
const DEFAULT_CLOUD_CONFIG = {
  url: "https://nwehlughjcbyoazvtqwq.supabase.co",
  key: "sb_publishable_xm_j0jYurD5RyRdvC3DEyw_tWQHhfRv",
};

const gridEl = document.getElementById("games-grid");
const filterBar = document.getElementById("filter-bar");
const searchInput = document.getElementById("search-input");
const envBadge = document.getElementById("env-badge");
const viewsBadge = document.getElementById("views-badge");
const toastEl = document.getElementById("hub-toast");
const workflowModal = document.getElementById("workflow-modal");
const accountModal = document.getElementById("account-modal");
const adminModal = document.getElementById("admin-modal");
const accountLabel = document.getElementById("account-label");

let allGames = [];
let activeCategory = "all";
let isLocalDevServer = false;
let hasLocalApi = false;
let adminUnlocked = false;
let unlockedPin = "";
let cachedVisitors = [];

function showToast(msg) {
  toastEl.textContent = msg;
  toastEl.classList.add("show");
  clearTimeout(showToast._t);
  showToast._t = setTimeout(() => toastEl.classList.remove("show"), 1900);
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

function setCurrentAccount(acc) {
  try {
    localStorage.setItem(STORAGE_ACCOUNT_KEY, JSON.stringify(acc));
  } catch (_) {}
  accountLabel.textContent = acc?.account || "訪客登入";
}

function getCloudConfig() {
  try {
    const raw = localStorage.getItem(STORAGE_CLOUD_KEY);
    if (raw) {
      const parsed = JSON.parse(raw);
      if (parsed && parsed.url && parsed.key) return parsed;
    }
  } catch (_) {}
  return { ...DEFAULT_CLOUD_CONFIG };
}

function buildSupabaseHeaders(key, extra = {}) {
  const headers = { apikey: key, "Content-Type": "application/json", ...extra };
  // Only add Bearer header for legacy JWT anon keys; modern sb_publishable_* keys use apikey directly
  if (key && key.startsWith("eyJ")) {
    headers.Authorization = `Bearer ${key}`;
  }
  return headers;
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
  const idx = rows.findIndex((r) => r.account === entry.account && (r.email || "") === (entry.email || ""));
  if (idx >= 0) {
    rows[idx].visits = Number(rows[idx].visits || 1) + 1;
    rows[idx].lastSeen = entry.lastSeen;
    rows[idx].device = entry.device || rows[idx].device;
    if (entry.lastGame) rows[idx].lastGame = entry.lastGame;
  } else {
    rows.unshift({
      account: entry.account,
      email: entry.email || "",
      device: entry.device,
      lastGame: entry.lastGame || "首頁瀏覽",
      visits: 1,
      firstSeen: entry.lastSeen,
      lastSeen: entry.lastSeen,
    });
  }
  rows.sort((a, b) => String(b.lastSeen || "").localeCompare(String(a.lastSeen || "")));
  return rows;
}

async function recordVisitorActivity(lastGame = "首頁瀏覽") {
  let acc = getCurrentAccount();
  if (!acc) {
    const guestId = "訪客-" + String(Math.floor(1000 + Math.random() * 9000));
    acc = { account: guestId, email: "" };
    setCurrentAccount(acc);
  }
  const entry = {
    account: acc.account,
    email: acc.email || "",
    device: detectDeviceLabel(),
    lastGame,
    lastSeen: nowFormatted(),
  };

  // 1) LocalStorage (works everywhere including file:// and GitHub Pages)
  const localRows = upsertVisitorRow(getLocalVisitors(), entry);
  saveLocalVisitors(localRows);

  // 2) Local Python server API (when running via server.py)
  if (hasLocalApi) {
    try {
      await fetch("/api/visitors", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(entry),
      });
    } catch (_) {}
  }

  // 3) Supabase Cloud Sync (cross-device global GitHub Pages tracking)
  const cloud = getCloudConfig();
  if (cloud.url && cloud.key) {
    try {
      const base = cloud.url.replace(/\/$/, "");
      await fetch(`${base}/rest/v1/gamehub_visitors`, {
        method: "POST",
        headers: buildSupabaseHeaders(cloud.key, { Prefer: "return=minimal" }),
        body: JSON.stringify({
          account: entry.account,
          email: entry.email,
          device: entry.device,
          last_game: entry.lastGame,
          visited_at: new Date().toISOString(),
        }),
      });
    } catch (_) {}
  }
  refreshSiteStatsBadge();
}

async function refreshSiteStatsBadge() {
  if (!viewsBadge) return;
  const cloud = getCloudConfig();
  if (cloud.url && cloud.key) {
    try {
      const base = cloud.url.replace(/\/$/, "");
      const r = await fetch(`${base}/rest/v1/rpc/get_site_stats`, {
        method: "POST",
        headers: buildSupabaseHeaders(cloud.key),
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
  }
  const localTotal = getLocalVisitors().reduce((s, r) => s + Number(r.visits || 1), 0);
  viewsBadge.textContent = `👁️ 瀏覽 ${localTotal} 次`;
}

async function fetchAllVisitors() {
  const cloud = getCloudConfig();
  if (cloud.url && cloud.key && unlockedPin) {
    try {
      const base = cloud.url.replace(/\/$/, "");
      const r = await fetch(`${base}/rest/v1/rpc/admin_list_visitors`, {
        method: "POST",
        headers: buildSupabaseHeaders(cloud.key),
        body: JSON.stringify({ pin_input: unlockedPin }),
      });
      if (r.ok) {
        const raw = await r.json();
        const agg = new Map();
        for (const item of raw) {
          const k = `${item.account}::${item.email || ""}`;
          const d = item.visited_at ? new Date(item.visited_at) : null;
          const pad = (n) => String(n).padStart(2, "0");
          const ts = d && !isNaN(d)
            ? `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`
            : String(item.visited_at || "").slice(0, 19);
          if (!agg.has(k)) {
            agg.set(k, {
              account: item.account,
              email: item.email || "",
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
        return { source: "🟢 本機伺服器", rows: data.visitors || [] };
      }
    } catch (_) {}
  }

  return { source: "💾 瀏覽器本機", rows: getLocalVisitors() };
}

function escapeHtml(s) {
  return String(s || "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

function renderAdminTable() {
  const q = (document.getElementById("admin-search").value || "").trim().toLowerCase();
  const filtered = cachedVisitors.filter((r) => {
    if (!q) return true;
    return `${r.account} ${r.email} ${r.device} ${r.lastGame}`.toLowerCase().includes(q);
  });

  document.getElementById("kpi-users").textContent = String(cachedVisitors.length);
  document.getElementById("kpi-visits").textContent = String(
    cachedVisitors.reduce((sum, r) => sum + Number(r.visits || 1), 0)
  );

  const tbody = document.getElementById("visitors-tbody");
  if (filtered.length === 0) {
    tbody.innerHTML = `<tr><td colspan="6" style="text-align:center;color:var(--muted);padding:20px;">尚無符合的造訪帳號紀錄</td></tr>`;
    return;
  }
  tbody.innerHTML = filtered
    .map(
      (r) => `
      <tr>
        <td><strong>${escapeHtml(r.account)}</strong></td>
        <td>${escapeHtml(r.email || "—")}</td>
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
  if (location.protocol === "file:") {
    isLocalDevServer = false;
    hasLocalApi = false;
    envBadge.textContent = "📂 離線模式";
    return;
  }
  if (location.hostname === "127.0.0.1" || location.hostname === "localhost") {
    try {
      const rApi = await fetch("/api/visitors", { cache: "no-store" });
      if (rApi.ok) hasLocalApi = true;
    } catch (_) {}
    try {
      const r = await fetch("./games/crispy-squishy/node_modules/three/package.json", { method: "HEAD" });
      if (r.ok) {
        isLocalDevServer = true;
        envBadge.textContent = "🟢 本機開發";
        return;
      }
    } catch (_) {}
  }
  isLocalDevServer = false;
  envBadge.textContent = "☁️ 雲端模式";
}

async function loadRegistry() {
  if (location.protocol === "file:") {
    allGames = FALLBACK_REGISTRY.games;
    return;
  }
  try {
    const res = await fetch("./hub/games.json", { cache: "no-store" });
    const data = await res.json();
    allGames = data.games || [];
  } catch (_) {
    allGames = FALLBACK_REGISTRY.games;
  }
}

function renderFilters() {
  const cats = ["all", ...new Set(allGames.map((g) => g.category).filter(Boolean))];
  filterBar.innerHTML = "";
  for (const cat of cats) {
    const btn = document.createElement("button");
    btn.className = "chip" + (cat === activeCategory ? " active" : "");
    btn.textContent = cat === "all" ? `全部 (${allGames.length})` : cat;
    btn.addEventListener("click", () => {
      activeCategory = cat;
      renderFilters();
      renderGames();
    });
    filterBar.appendChild(btn);
  }
}

function renderGames() {
  const q = (searchInput.value || "").trim().toLowerCase();
  const filtered = allGames.filter((g) => {
    if (activeCategory !== "all" && g.category !== activeCategory) return false;
    if (!q) return true;
    const hay = `${g.title} ${g.subtitle} ${g.description} ${(g.tags || []).join(" ")}`.toLowerCase();
    return hay.includes(q);
  });

  gridEl.innerHTML = "";

  for (const g of filtered) {
    const isSoon = g.status === "coming-soon";
    const card = document.createElement("article");
    card.className = "game-card" + (isSoon ? " coming-soon" : "");

    if (isSoon) {
      card.innerHTML = `
        <div class="card-cover coming-soon-cover" style="background: ${g.accentGradient || "linear-gradient(135deg,#333,#666)"}">
          <div class="cover-badges">
            <span class="pill-cat">${g.category || "Game"}</span>
            <span class="pill-ver">${g.version || "即將推出"}</span>
          </div>
          <div class="cs-emoji">${g.icon || "✨"}</div>
          <span class="cs-ribbon">COMING SOON</span>
        </div>
        <div class="card-body">
          <h2 class="card-title">${g.title}</h2>
          <div class="card-sub">${g.subtitle || "即將推出"}</div>
          <p class="card-desc">${g.description || ""}</p>
          <div class="tag-row">
            ${(g.tags || []).map((t) => `<span class="tag">${t}</span>`).join("")}
          </div>
          <div class="card-actions">
            <button class="btn-coming-soon" type="button">🔔 即將推出・敬請期待</button>
          </div>
        </div>
      `;
      card.querySelector(".btn-coming-soon").addEventListener("click", () => {
        showToast(`✨「${g.title}」開發規劃中，敬請期待！`);
      });
    } else {
      const launchUrl = isLocalDevServer && g.devUrl ? g.devUrl : (g.standaloneUrl || g.devUrl);
      card.innerHTML = `
        <div class="card-cover">
          <img src="${g.thumbnail}" alt="${g.title}" />
          <div class="cover-badges">
            <span class="pill-cat">${g.category || "Game"}</span>
            <span class="pill-ver">${g.version || "v1.0"}</span>
          </div>
        </div>
        <div class="card-body">
          <h2 class="card-title">${g.title}</h2>
          <div class="card-sub">${g.subtitle || ""}</div>
          <p class="card-desc">${g.description || ""}</p>
          <div class="tag-row">
            ${(g.tags || []).map((t) => `<span class="tag">${t}</span>`).join("")}
          </div>
          <div class="card-actions">
            <a class="btn-play" href="${launchUrl}">▶ 開始遊玩</a>
            ${
              g.standaloneUrl
                ? `<a class="btn-share" href="${g.standaloneUrl}" download="${g.shareDownloadName || g.id + ".html"}" title="下載單檔分享版">📤 分享檔</a>`
                : ""
            }
          </div>
        </div>
      `;
      card.querySelector(".btn-play").addEventListener("click", () => {
        recordVisitorActivity(g.title);
      });
    }
    gridEl.appendChild(card);
  }
}

// =============================================================================
// EVENTS: ACCOUNT MODAL, ADMIN DASHBOARD & WORKFLOW MODAL
// =============================================================================

searchInput.addEventListener("input", renderGames);
document.getElementById("btn-workflow").addEventListener("click", () => workflowModal.classList.remove("hidden"));
document.getElementById("close-workflow").addEventListener("click", () => workflowModal.classList.add("hidden"));
workflowModal.addEventListener("click", (e) => {
  if (e.target === workflowModal) workflowModal.classList.add("hidden");
});

// Visitor Account Modal
document.getElementById("btn-account").addEventListener("click", () => {
  const cur = getCurrentAccount();
  document.getElementById("input-account").value = cur?.account?.startsWith("訪客-") ? "" : (cur?.account || "");
  document.getElementById("input-email").value = cur?.email || "";
  accountModal.classList.remove("hidden");
});
document.getElementById("close-account").addEventListener("click", () => accountModal.classList.add("hidden"));
accountModal.addEventListener("click", (e) => {
  if (e.target === accountModal) accountModal.classList.add("hidden");
});

document.getElementById("account-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const accName = document.getElementById("input-account").value.trim();
  const email = document.getElementById("input-email").value.trim();
  if (!accName) return;
  setCurrentAccount({ account: accName, email });
  accountModal.classList.add("hidden");
  await recordVisitorActivity("帳號登入");
  showToast(`👋 歡迎，${accName}！`);
});

document.getElementById("btn-guest-enter").addEventListener("click", async () => {
  accountModal.classList.add("hidden");
  await recordVisitorActivity("首頁瀏覽");
});

// Admin Modal + PIN Gate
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

document.getElementById("pin-form").addEventListener("submit", (e) => {
  e.preventDefault();
  const val = document.getElementById("input-pin").value.trim();
  if (val === ADMIN_PIN) {
    adminUnlocked = true;
    unlockedPin = val;
    document.getElementById("admin-pin-gate").classList.add("hidden");
    document.getElementById("admin-content").classList.remove("hidden");
    const cloud = getCloudConfig();
    document.getElementById("sb-url").value = cloud.url || "";
    document.getElementById("sb-key").value = cloud.key || "";
    refreshAdminDashboard();
  } else {
    document.getElementById("pin-error").classList.remove("hidden");
  }
});

document.querySelectorAll("[data-admin-tab]").forEach((btn) => {
  btn.addEventListener("click", () => {
    const tab = btn.dataset.adminTab;
    document.querySelectorAll("[data-admin-tab]").forEach((b) => b.classList.toggle("active", b === btn));
    document.getElementById("admin-tab-visitors").classList.toggle("hidden", tab !== "visitors");
    document.getElementById("admin-tab-cloud").classList.toggle("hidden", tab !== "cloud");
  });
});

document.getElementById("admin-search").addEventListener("input", renderAdminTable);
document.getElementById("btn-refresh-visitors").addEventListener("click", refreshAdminDashboard);

document.getElementById("btn-export-csv").addEventListener("click", () => {
  const header = "帳號,聯絡ID,裝置系統,最後遊玩,造訪次數,最後造訪時間\n";
  const body = cachedVisitors
    .map((r) => [r.account, r.email, r.device, r.lastGame, r.visits, r.lastSeen].map((x) => `"${String(x || "").replace(/"/g, '""')}"`).join(","))
    .join("\n");
  const blob = new Blob(["\ufeff" + header + body], { type: "text/csv;charset=utf-8;" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "gamehub_visitors.csv";
  a.click();
  showToast("⬇ 已匯出訪客帳號 CSV");
});

document.getElementById("btn-clear-visitors").addEventListener("click", async () => {
  saveLocalVisitors([]);
  if (hasLocalApi) {
    try {
      await fetch("/api/visitors/clear", { method: "POST" });
    } catch (_) {}
  }
  const cloud = getCloudConfig();
  if (cloud.url && cloud.key && unlockedPin) {
    try {
      const base = cloud.url.replace(/\/$/, "");
      await fetch(`${base}/rest/v1/rpc/admin_clear_visitors`, {
        method: "POST",
        headers: buildSupabaseHeaders(cloud.key),
        body: JSON.stringify({ pin_input: unlockedPin }),
      });
    } catch (_) {}
  }
  await refreshAdminDashboard();
  showToast("🗑 已清空雲端與本機造訪紀錄");
});

document.getElementById("cloud-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const url = document.getElementById("sb-url").value.trim();
  const key = document.getElementById("sb-key").value.trim();
  localStorage.setItem(STORAGE_CLOUD_KEY, JSON.stringify({ url, key }));
  await refreshAdminDashboard();
  showToast(url && key ? "☁️ 已儲存雲端設定並重新載入" : "💾 已切回本機模式");
});

document.getElementById("btn-copy-sql").addEventListener("click", () => {
  const sql = `create table if not exists public.gamehub_visitors (
  id bigint generated always as identity primary key,
  account text not null,
  email text default '',
  device text default '',
  last_game text default '',
  visited_at timestamptz default now()
);
alter table public.gamehub_visitors enable row level security;
create policy "allow_insert" on public.gamehub_visitors for insert with check (true);
create policy "allow_select" on public.gamehub_visitors for select using (true);`;
  navigator.clipboard?.writeText(sql).catch(() => {});
  showToast("📋 已複製 Supabase 資料表 SQL");
});

(async () => {
  await detectRuntimeMode();
  await loadRegistry();
  const cur = getCurrentAccount();
  if (cur?.account) {
    accountLabel.textContent = cur.account;
    recordVisitorActivity("首頁瀏覽");
  } else {
    recordVisitorActivity("首頁瀏覽");
    // Prompt first-time visitor gently once to register their nickname/account (skippable via ✕ or 訪客略過)
    try {
      if (!localStorage.getItem(STORAGE_PROMPTED_KEY)) {
        localStorage.setItem(STORAGE_PROMPTED_KEY, "1");
        accountModal.classList.remove("hidden");
      }
    } catch (_) {}
  }
  renderFilters();
  renderGames();
})();
