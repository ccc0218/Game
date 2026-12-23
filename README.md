# 🎮 Game Studio (`Game`)

個人遊戲專案統一管理倉庫，內建極簡 **Game Studio Hub UI**，點選卡片即可直接遊玩、下載單檔分享給朋友，並支援透過 **Git + Antigravity (AGY)** 在不同電腦間無縫同步修改。

## 目前收錄遊戲
1. **數位脆皮捏捏工坊 (`games/crispy-squishy`)**
   - 6 款 3D 脆皮捏捏作品：🍰 草莓千層蛋糕、🩷 奶油馬卡龍、🍡 冰糖葫蘆、🍩 淋面甜甜圈、🍯 流心蜂蜜蜂巢、🍦 冷凍杏仁雪糕。
   - 217 組 44.1 kHz 雙耳立體聲隨機 ASMR 音效（6 大質地獨立聲學引擎）。
   - 已同步產生離線單檔分享版：`games/crispy-squishy/share/數位脆皮捏捏工坊.html`（直接傳給朋友雙擊即可離線遊玩）。
2. **3D 物理史萊姆工坊 (`games/slime-lab`)**
   - 擬真光學折射、日夜光影與 3D 軟體形變。
3. **Snake Odyssey 貪食蛇奧德賽 (`games/snake-odyssey`)**
   - 10 大主題關卡（經典、草原、深海加速帶、晴空雲海、熔岩、叢林野蛇、賽博龐克雷射與傳送門、星際隕石、夢幻星光軌跡、魔王地獄雙階段像素愛心戰）。
   - 支援電腦鍵盤（方向鍵 / WASD）與**手機觸控滑動方向**遊玩。
   - 離線單檔分享版：`games/snake-odyssey/snake_odyssey.html`（Mac / Windows / 手機皆可一鍵開啟）。

## 快速啟動
- **線上遊玩（啟用 GitHub Pages 後）**：`https://ccc0218.github.io/Game/`（手機、Mac、Windows 直接點開就能玩）
- **直接開啟（零安裝）**：直接雙擊根目錄 `index.html`，或直接傳送 `games/crispy-squishy/share/數位脆皮捏捏工坊.html` 給朋友。
- **本機開發伺服器**：執行 `python server.py`（或雙擊 `start_game_hub.bat`）開啟 `http://127.0.0.1:8765/`。

## 跨裝置 Git + AGY 開發流程
```bash
# 1. 在新電腦複製倉庫
git clone https://github.com/ccc0218/Game.git
cd Game

# 2. 若要修改脆皮捏捏的 3D 模型或重建單檔分享 HTML
cd games/crispy-squishy
npm install
uv venv --python 3.12 .venv
uv pip install --python .venv/Scripts/python.exe numpy scipy trimesh pillow pygltflib
.venv/Scripts/python.exe scripts/build_portable.py

# 3. 推送最新進度回 GitHub
git add .
git commit -m "feat: update game project"
git push
```

## 如何加入下一款新遊戲
1. 在 `games/<new-game-id>/` 建立新遊戲資料夾。
2. 在 `hub/games.json` 的 `"games"` 陣列中新增一筆卡片設定（含封面縮圖、標題、路徑與連結）。
3. 重新整理 `index.html` 即可在總覽畫面直接點選啟動！
