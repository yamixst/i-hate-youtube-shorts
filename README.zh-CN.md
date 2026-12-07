# <img src="icons/icon.svg" width="28" height="28" alt="I hate YouTube Shorts 图标" valign="middle"> I hate YouTube Shorts

[![CI](https://github.com/yamixst/i-hate-youtube-shorts/actions/workflows/ci.yml/badge.svg)](https://github.com/yamixst/i-hate-youtube-shorts/actions/workflows/ci.yml)
[![Manifest V3](https://img.shields.io/badge/Manifest-V3-4285F4?logo=googlechrome&logoColor=white)](manifest.json)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Privacy: Zero Data](https://img.shields.io/badge/Privacy-Zero%20Data%20Collection-2ea44f)](PRIVACY.md)

[English](README.md) | [Русский](README.ru.md) | **简体中文** | [繁體中文](README.zh-TW.md)

一款轻量级、注重隐私的 **Manifest V3 Chrome 扩展程序**，用于**隐藏、移除或屏蔽 YouTube Shorts**，并支持按 YouTube 页面分区单独开关。同时支持**桌面版（`www.youtube.com`）**与**移动版（`m.youtube.com`）**，兼容 Chrome、Edge、Brave、Opera、Vivaldi 等 Chromium 浏览器，零追踪、零外部依赖。

![I hate YouTube Shorts Chrome 扩展弹窗与不含 Shorts 的清爽 YouTube 信息流](store/screenshot-1-popup.png)

## 功能特性 — 可隐藏 YouTube Shorts 的位置

所有筛选开关默认启用，可在扩展弹窗中逐项控制（界面支持**英文**、**俄文**、**简体中文**与**繁体中文**）：

- **全部位置** — 一键切换所有分区的 Shorts 隐藏开关
- **订阅内容** — 从订阅动态中移除 Shorts 推荐架与卡片
- **首页** — 隐藏 YouTube 首页中的 Shorts 内容
- **搜索结果** — 隐藏 Shorts 卡片、内容架及本地化的 Shorts 搜索筛选标签
- **视频页面** — 移除播放器旁或下方推荐列表中的 Shorts
- **频道页面** — 隐藏频道页面中的 Shorts 区块及 Shorts 标签页
- **其他页面** — 隐藏历史记录、播放列表及“我”页面中的 Shorts
- **Shorts 菜单项** — 移除桌面端侧边栏与移动端底部导航栏中的 Shorts 按钮

混合内容架中的常规长视频会保持可见，单页应用（SPA）跳转无需刷新即可生效，且你仍可直接访问 [youtube.com/shorts](https://www.youtube.com/shorts)。

![隐藏 YouTube Shorts 内容架和侧边栏按钮前后的对比效果](store/screenshot-3-before-after.png)

## 支持的浏览器

兼容所有支持 Manifest V3 的 Chromium 内核浏览器（Chromium 105+）：

- **Google Chrome**
- **Microsoft Edge**
- **Brave**
- **Opera**
- **Vivaldi**
- **Arc** 及其他 Chromium 浏览器

同时支持桌面端（`www.youtube.com`）和移动端网页版（`m.youtube.com`）YouTube。

## 安装方法

### 加载已解压的扩展程序（Chrome、Edge、Brave、Chromium）

1. 克隆本仓库，或从 [GitHub Releases](https://github.com/yamixst/i-hate-youtube-shorts/releases) 下载最新 `.zip` 发布包：
   ```bash
   git clone https://github.com/yamixst/i-hate-youtube-shorts.git
   ```
2. 打开 `chrome://extensions`（或 `edge://extensions` / `brave://extensions`）。
3. 开启右上角的**开发者模式**。
4. 点击**加载已解压的扩展程序**，选择仓库目录（或解压后的发布文件夹）。

## 常见问题（FAQ）

### 如何在 Chrome 中隐藏或移除 YouTube Shorts？
从本仓库或 Release 压缩包安装 **I hate YouTube Shorts**。所有分区开关默认开启，安装后首页、搜索结果与侧边栏中的 Shorts 会立即消失。

### 可以只隐藏特定页面的 YouTube Shorts 吗？
可以。点击扩展弹窗即可按页面单独控制，例如仅隐藏**首页**和**搜索结果**中的 Shorts，同时在**频道页面**保留显示。

### 这会阻止直接打开 `youtube.com/shorts` 链接吗？
不会。当你主动点击 `youtube.com/shorts` 链接时仍可正常播放，混合内容架中的普通视频也不会被误隐藏。

### 支持 Edge、Brave 或移动版 YouTube 吗？
支持。作为零外部依赖的标准 Manifest V3 扩展，它适用于 Chrome、Edge、Brave、Opera、Vivaldi 等 Chromium 浏览器，并同时支持 `www.youtube.com` 和 `m.youtube.com`。

### 扩展会追踪浏览记录吗？
不会。本扩展 100% 本地运行，不发起任何网络请求，无统计分析或广告，仅在 `chrome.storage.local` 中保存你的开关设置。

## 开发与测试

运行本地 Chromium 浏览器测试套件（需要 Python 3 以及 `chromium` / `google-chrome`，或通过 `CHROME_BIN` 指定路径）：

```bash
python3 tests/run_fixtures.py
```

开发指南请参见 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 打包与发布

校验 manifest、图标、多语言文件和 MV3 CSP 规则，并生成用于上传到 Chrome Web Store 的干净压缩包（`dist/i-hate-youtube-shorts-<version>.zip`）：

```bash
python3 scripts/build_release.py
```

商店文案、权限说明和提交清单位于 [`store/LISTING.md`](store/LISTING.md)。`store/` 中的图片资源可通过以下命令重新生成：

```bash
python3 scripts/generate_store_assets.py
```

推送与 `manifest.json` 版本号匹配的标签（例如 `v3.0.0`）后，[`.github/workflows/release.yml`](.github/workflows/release.yml) 会自动运行测试、构建 `.zip` 压缩包并发布 GitHub Release。

## 故障排查

YouTube 偶尔会调整页面 DOM 结构。如果 Shorts 再次出现，欢迎[提交 Issue](https://github.com/yamixst/i-hate-youtube-shorts/issues) 反馈，或更新 [`content.js`](content.js) 顶部的选择器。

## 隐私说明

本扩展 100% 本地运行，不发起任何网络请求，也不收集任何用户数据。详情请参阅 [`PRIVACY.md`](PRIVACY.md)。

## 许可证

本项目基于 [MIT License](LICENSE) 发布。

---

*免责声明：本项目为独立开发项目，与 YouTube 或 Google LLC 无任何关联，亦未获得其认可或赞助。*
