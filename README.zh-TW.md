# <img src="icons/icon.svg" width="28" height="28" alt="" valign="middle"> I hate YouTube Shorts

[English](README.md) | [Русский](README.ru.md) | [简体中文](README.zh-CN.md) | **繁體中文**

一款輕量級 Manifest V3 Chrome 擴充功能，支援依 YouTube 頁面分區單獨切換，隱藏 YouTube Shorts。同時支援桌面版（`www.youtube.com`）與行動版（`m.youtube.com`），零資料收集，且不需任何外部相依套件。

![I hate YouTube Shorts 彈出視窗與清爽的 YouTube 動態消息](store/screenshot-1-popup.png)

## 隱藏位置選項

所有選項預設皆為開啟，可在擴充功能彈出視窗中個別切換：

- **全部位置**（一鍵切換所有選項）
- **訂閱內容**
- **首頁**
- **搜尋結果**（包含在地化的 Shorts 搜尋篩選器）
- **影片頁面**（播放器旁或下方的推薦內容）
- **頻道頁面**（包含 Shorts 分頁）
- **其他頁面**（例如觀看紀錄、播放清單與「你」）
- **Shorts 選單項目**（桌面版側邊欄與行動版底部導覽列）

混合內容區塊中的一般影片仍會保持顯示；若有需要，你依然可以直接開啟 [youtube.com/shorts](https://www.youtube.com/shorts)。

## 安裝方式

### 載入未封裝項目（開發 / 手動安裝）

1. 複製本儲存庫或下載發行壓縮檔。
2. 在 Chrome 或 Chromium 中開啟 `chrome://extensions`。
3. 開啟右上角的**開發人員模式**。
4. 點選**載入未封裝項目**，並選擇儲存庫資料夾（或解壓縮後的發行資料夾）。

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

YouTube 不定期會更新頁面結構。若 Shorts 再次出現，歡迎回報 Issue 或更新 [`content.js`](content.js) 頂端的選擇器。

## 隱私權

本擴充功能 100% 於本機執行，不會發出任何網路請求，也不會收集任何使用者資料。詳情請見 [`PRIVACY.md`](PRIVACY.md)。

## 授權條款

本專案採用 [MIT License](LICENSE) 授權。

---

*免責聲明：本專案為獨立專案，與 YouTube 或 Google LLC 無任何關聯，亦未獲得其認可或贊助。*
