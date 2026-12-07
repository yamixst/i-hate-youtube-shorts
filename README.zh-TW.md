# <img src="icons/icon.svg" width="28" height="28" alt="I hate YouTube Shorts 圖示" valign="middle"> I hate YouTube Shorts

[![CI](https://github.com/yamixst/i-hate-youtube-shorts/actions/workflows/ci.yml/badge.svg)](https://github.com/yamixst/i-hate-youtube-shorts/actions/workflows/ci.yml)
[![Manifest V3](https://img.shields.io/badge/Manifest-V3-4285F4?logo=googlechrome&logoColor=white)](manifest.json)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Privacy: Zero Data](https://img.shields.io/badge/Privacy-Zero%20Data%20Collection-2ea44f)](PRIVACY.md)

[English](README.md) | [Русский](README.ru.md) | [简体中文](README.zh-CN.md) | **繁體中文**

一款輕量級、注重隱私的 **Manifest V3 Chrome 擴充功能**，可協助你**隱藏、移除或封鎖 YouTube Shorts**，並支援依 YouTube 頁面分區單獨切換。同時支援**桌面版（`www.youtube.com`）**與**行動版（`m.youtube.com`）**，相容 Chrome、Edge、Brave、Opera、Vivaldi 等 Chromium 瀏覽器，零追蹤且無任何外部相依套件。

![I hate YouTube Shorts Chrome 擴充功能彈出視窗與不含 Shorts 的清爽 YouTube 動態消息](store/screenshot-1-popup.png)

## 功能特色 — 可隱藏 YouTube Shorts 的位置

所有篩選選項預設皆為開啟，可在擴充功能彈出視窗中個別切換（介面支援**英文**、**俄文**、**簡體中文**與**繁體中文**）：

- **全部位置** — 一鍵切換所有分區的 Shorts 隱藏設定
- **訂閱內容** — 從訂閱動態中移除 Shorts 區塊與卡片
- **首頁** — 隱藏 YouTube 首頁上的 Shorts 推薦內容
- **搜尋結果** — 隱藏 Shorts 卡片、內容列與在地化的 Shorts 搜尋篩選條件
- **影片頁面** — 移除播放器旁或下方推薦清單中的 Shorts
- **頻道頁面** — 隱藏頻道頁面中的 Shorts 區塊與 Shorts 分頁
- **其他頁面** — 隱藏觀看紀錄、播放清單與「你」頁面中的 Shorts
- **Shorts 選單項目** — 移除桌面版側邊欄與行動版底部導覽列中的 Shorts 按鈕

混合內容區塊中的一般長影片仍會保持顯示，單頁應用程式（SPA）切換頁面時不需重新載入即可生效，且你依然可以直接開啟 [youtube.com/shorts](https://www.youtube.com/shorts)。

![隱藏 YouTube Shorts 區塊與側邊欄按鈕前後的對比效果](store/screenshot-3-before-after.png)

## 支援的瀏覽器

相容所有支援 Manifest V3 的 Chromium 核心瀏覽器（Chromium 105+）：

- **Google Chrome**
- **Microsoft Edge**
- **Brave**
- **Opera**
- **Vivaldi**
- **Arc** 及其他 Chromium 瀏覽器

同時支援桌面版（`www.youtube.com`）與行動網頁版（`m.youtube.com`）YouTube。

## 安裝方式

### 載入未封裝項目（Chrome、Edge、Brave、Chromium）

1. 複製本儲存庫，或從 [GitHub Releases](https://github.com/yamixst/i-hate-youtube-shorts/releases) 下載最新的 `.zip` 發行壓縮檔：
   ```bash
   git clone https://github.com/yamixst/i-hate-youtube-shorts.git
   ```
2. 開啟 `chrome://extensions`（或 `edge://extensions` / `brave://extensions`）。
3. 開啟右上角的**開發人員模式**。
4. 點選**載入未封裝項目**，並選擇儲存庫資料夾（或解壓縮後的發行資料夾）。

## 常見問題（FAQ）

### 如何在 Chrome 中隱藏或移除 YouTube Shorts？
從本儲存庫或 Release 壓縮檔安裝 **I hate YouTube Shorts**。所有分區開關預設皆已啟用，安裝後首頁、搜尋結果與側邊欄中的 Shorts 會立即消失。

### 可以只隱藏特定頁面的 YouTube Shorts 嗎？
可以。開啟擴充功能彈出視窗即可個別切換各區塊，例如只隱藏**首頁**與**搜尋結果**中的 Shorts，並保留**頻道頁面**顯示。

### 這會阻擋直接開啟 `youtube.com/shorts` 連結嗎？
不會。當你主動開啟 `youtube.com/shorts` 連結時仍可正常觀看，混合區塊中的一般影片也絕不會被隱藏。

### 支援 Edge、Brave 或行動版 YouTube 嗎？
支援。這是無外部相依套件的標準 Manifest V3 擴充功能，可在 Chrome、Edge、Brave、Opera、Vivaldi 等 Chromium 瀏覽器運作，並同時支援 `www.youtube.com` 與 `m.youtube.com`。

### 擴充功能會追蹤瀏覽紀錄嗎？
不會。本擴充功能 100% 於本機執行，不會發出任何網路請求，沒有任何分析追蹤或廣告，僅於 `chrome.storage.local` 儲存你的開關偏好設定。

## 開發與測試

執行本機 Chromium 瀏覽器測試套件（需要 Python 3 與 `chromium` / `google-chrome`，或透過 `CHROME_BIN` 指定路徑）：

```bash
python3 tests/run_fixtures.py
```

開發規範請參閱 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 打包與發行

驗證 manifest、圖示、多語系檔案與 MV3 CSP 規則，並建置可用於上傳 Chrome Web Store 的乾淨壓縮檔（`dist/i-hate-youtube-shorts-<version>.zip`）：

```bash
python3 scripts/build_release.py
```

商店文案、權限說明與提交檢查清單位於 [`store/LISTING.md`](store/LISTING.md)。`store/` 中的圖像素材可使用下列指令重新產生：

```bash
python3 scripts/generate_store_assets.py
```

推送與 `manifest.json` 版本相符的標籤（例如 `v3.0.0`）後，[`.github/workflows/release.yml`](.github/workflows/release.yml) 會自動執行測試、建置 `.zip` 壓縮檔並發布 GitHub Release。

## 疑難排解

YouTube 不定期會更新頁面結構。若 Shorts 再次出現，歡迎[回報 Issue](https://github.com/yamixst/i-hate-youtube-shorts/issues) 或更新 [`content.js`](content.js) 頂端的選擇器。

## 隱私權

本擴充功能 100% 於本機執行，不會發出任何網路請求，也不會收集任何使用者資料。詳情請見 [`PRIVACY.md`](PRIVACY.md)。

## 授權條款

本專案採用 [MIT License](LICENSE) 授權。

---

*免責聲明：本專案為獨立專案，與 YouTube 或 Google LLC 無任何關聯，亦未獲得其認可或贊助。*
