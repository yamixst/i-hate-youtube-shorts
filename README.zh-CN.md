# <img src="icons/icon.svg" width="28" height="28" alt="" valign="middle"> I hate YouTube Shorts

[English](README.md) | [Русский](README.ru.md) | **简体中文** | [繁體中文](README.zh-TW.md)

一款轻量级 Manifest V3 Chrome 扩展程序，支持按 YouTube 页面分区单独开关，隐藏 YouTube Shorts。同时适用于桌面版（`www.youtube.com`）和移动版（`m.youtube.com`），零数据收集，无需任何外部依赖。

![I hate YouTube Shorts 弹窗界面与干净的 YouTube 信息流](store/screenshot-1-popup.png)

## 隐藏位置选项

所有选项默认开启，均可在扩展弹窗中单独切换：

- **全部位置**（一键切换所有选项）
- **订阅内容**
- **首页**
- **搜索结果**（包括本地化的 Shorts 搜索筛选器）
- **视频页面**（播放器旁或下方的推荐内容）
- **频道页面**（包括 Shorts 标签页）
- **其他页面**（例如历史记录、播放列表和“我”）
- **Shorts 菜单项**（桌面端侧边栏和移动端底部导航栏）

混合内容架中的常规视频会保持可见；如有需要，你仍可以直接访问 [youtube.com/shorts](https://www.youtube.com/shorts)。

## 安装方法

### 加载已解压的扩展程序（开发 / 手动安装）

1. 克隆本仓库或下载发布压缩包。
2. 在 Chrome 或 Chromium 中打开 `chrome://extensions`。
3. 开启右上角的**开发者模式**。
4. 点击**加载已解压的扩展程序**，选择仓库文件夹（或解压后的发布目录）。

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

YouTube 偶尔会调整页面 DOM 结构。如果 Shorts 再次出现，欢迎提交 Issue 反馈，或更新 [`content.js`](content.js) 顶部的选择器。

## 隐私说明

本扩展 100% 本地运行，不发起任何网络请求，也不收集任何用户数据。详情请参阅 [`PRIVACY.md`](PRIVACY.md)。

## 许可证

本项目基于 [MIT License](LICENSE) 发布。

---

*免责声明：本项目为独立开发项目，与 YouTube 或 Google LLC 无任何关联，亦未获得其认可或赞助。*
