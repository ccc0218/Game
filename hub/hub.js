/**
 * Game Studio Hub — Dynamic Multi-Game Launcher
 * Works seamlessly in all 3 modes:
 *  1) Local Dev Server (`python server.py` -> uses live devUrl with instant reload)
 *  2) GitHub Pages (`https://<user>.github.io/Game/` -> automatically uses standaloneUrl)
 *  3) Direct file:// double-click (uses embedded fallback registry + standaloneUrl)
 */

const FALLBACK_REGISTRY = {
  games: [
    {
      id: "crispy-squishy",
      title: "數位脆皮捏捏工坊",
      subtitle: "3D 物理形變 × 6 大質地 217 組雙耳隨機 ASMR",
      description:
        "收錄草莓千層蛋糕、奶油馬卡龍、冰糖葫蘆、淋面甜甜圈、流心蜂蜜蜂巢與冷凍杏仁雪糕 6 款作品，每款具備獨立 Voronoi 脆皮碎裂、慢回彈柔體與專屬雙耳 ASMR 音效。",
      version: "v1.6",
      status: "playable",
      category: "3D ASMR",
      tags: ["Three.js", "3D 建模", "ASMR", "6 款作品"],
      thumbnail: "./hub/thumbs/crispy-squishy.jpg",
      devUrl: "./games/crispy-squishy/web/index.html",
      standaloneUrl: "./games/crispy-squishy/share/數位脆皮捏捏工坊.html",
      shareDownloadName: "數位脆皮捏捏工坊.html",
      repoPath: "games/crispy-squishy",
      updatedAt: "2026-12-14",
    },
  ],
};

const gridEl = document.getElementById("games-grid");
const filterBar = document.getElementById("filter-bar");
const searchInput = document.getElementById("search-input");
const envBadge = document.getElementById("env-badge");
const toastEl = document.getElementById("hub-toast");
const workflowModal = document.getElementById("workflow-modal");

let allGames = [];
let activeCategory = "all";
let isLocalDevServer = false;

function showToast(msg) {
  toastEl.textContent = msg;
  toastEl.classList.add("show");
  clearTimeout(showToast._t);
  showToast._t = setTimeout(() => toastEl.classList.remove("show"), 1800);
}

async function detectRuntimeMode() {
  if (location.protocol === "file:") {
    isLocalDevServer = false;
    envBadge.textContent = "📂 離線本機模式";
    return;
  }
  // Check if local dev server has node_modules for live dev mode
  if (location.hostname === "127.0.0.1" || location.hostname === "localhost") {
    try {
      const r = await fetch("./games/crispy-squishy/node_modules/three/package.json", { method: "HEAD" });
      if (r.ok) {
        isLocalDevServer = true;
        envBadge.textContent = "🟢 本機開發模式";
        return;
      }
    } catch (_) {}
  }
  isLocalDevServer = false;
  envBadge.textContent = "☁️ 雲端 / 單檔模式";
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
    btn.textContent = cat === "all" ? `全部專案 (${allGames.length})` : cat;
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
    const launchUrl = isLocalDevServer && g.devUrl ? g.devUrl : (g.standaloneUrl || g.devUrl);
    const card = document.createElement("article");
    card.className = "game-card";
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
        <div class="path-line" data-path="${g.repoPath}" title="點擊複製專案資料夾路徑（方便用 AGY 修改）">
          <span>📁 <code>${g.repoPath}</code></span>
          <span>複製路徑</span>
        </div>
        <div class="card-actions">
          <a class="btn-play" href="${launchUrl}">▶ 開始遊玩</a>
          ${
            g.standaloneUrl
              ? `<a class="btn-share" href="${g.standaloneUrl}" download="${g.shareDownloadName || g.id + ".html"}" title="下載可離線直接傳給朋友的單檔 HTML">📤 分享檔</a>`
              : ""
          }
        </div>
      </div>
    `;

    card.querySelector(".path-line").addEventListener("click", () => {
      navigator.clipboard?.writeText(g.repoPath).catch(() => {});
      showToast(`已複製路徑：${g.repoPath}`);
    });
    gridEl.appendChild(card);
  }

  // Always show "+ Add Next Game Project" guide slot
  const addCard = document.createElement("button");
  addCard.className = "add-card";
  addCard.innerHTML = `
    <div class="add-plus">＋</div>
    <h3>新增下一款遊戲專案</h3>
    <p>在 <code>games/</code> 建立新遊戲並註冊至 <code>hub/games.json</code>，即可在任何電腦透過 Git 與 AGY 統一管理！</p>
  `;
  addCard.addEventListener("click", () => workflowModal.classList.remove("hidden"));
  gridEl.appendChild(addCard);
}

searchInput.addEventListener("input", renderGames);
document.getElementById("btn-workflow").addEventListener("click", () => workflowModal.classList.remove("hidden"));
document.getElementById("close-workflow").addEventListener("click", () => workflowModal.classList.add("hidden"));
workflowModal.addEventListener("click", (e) => {
  if (e.target === workflowModal) workflowModal.classList.add("hidden");
});

(async () => {
  await detectRuntimeMode();
  await loadRegistry();
  renderFilters();
  renderGames();
})();
