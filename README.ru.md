# <img src="icons/icon.svg" width="28" height="28" alt="Иконка I hate YouTube Shorts" valign="middle"> I hate YouTube Shorts

[![CI](https://github.com/yamixst/i-hate-youtube-shorts/actions/workflows/ci.yml/badge.svg)](https://github.com/yamixst/i-hate-youtube-shorts/actions/workflows/ci.yml)
[![Manifest V3](https://img.shields.io/badge/Manifest-V3-4285F4?logo=googlechrome&logoColor=white)](manifest.json)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Privacy: Zero Data](https://img.shields.io/badge/Privacy-Zero%20Data%20Collection-2ea44f)](PRIVACY.md)

[English](README.md) | **Русский** | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md)

Лёгкое расширение на базе **Manifest V3**, которое позволяет **скрыть, убрать или отключить YouTube Shorts** с отдельными настройками для каждого раздела YouTube. Работает на **десктопной (`www.youtube.com`)** и **мобильной (`m.youtube.com`)** версиях в Chrome, Edge, Brave, Opera, Vivaldi и других браузерах на базе Chromium — без сбора данных и внешних зависимостей.

![Окно расширения I hate YouTube Shorts и чистая лента YouTube без Shorts](store/screenshot-1-popup.png)

## Возможности — где скрывать YouTube Shorts

Все фильтры включены по умолчанию и могут переключаться по отдельности во всплывающем окне расширения (интерфейс доступен на **английском**, **русском**, **упрощённом китайском** и **традиционном китайском** языках):

- **Везде** — общий переключатель для скрытия или показа Shorts во всех разделах сразу
- **Подписки** — убирает полки и карточки Shorts из ленты подписок
- **Главная** — скрывает рекомендации YouTube Shorts на главной странице
- **Результаты поиска** — скрывает карточки, полки и локализованные фильтры поиска Shorts
- **Страницы видео** — убирает Shorts из рекомендаций рядом с плеером или под ним
- **Страницы каналов** — скрывает полки Shorts и вкладку Shorts на страницах каналов
- **Другие страницы** — скрывает Shorts в Истории, плейлистах и разделе «Вы»
- **Пункт меню Shorts** — убирает кнопку Shorts из боковой панели на ПК и нижней навигации на мобильных устройствах

Обычные видео внутри смешанных полок остаются видимыми, переходы внутри SPA обрабатываются без перезагрузки страницы, а при желании вы всё ещё можете открыть [youtube.com/shorts](https://www.youtube.com/shorts) напрямую.

![Сравнение YouTube до и после скрытия полок Shorts и пункта меню](store/screenshot-3-before-after.png)

## Поддерживаемые браузеры

Работает в любом браузере на базе Chromium с поддержкой Manifest V3 (Chromium 105+):

- **Google Chrome**
- **Microsoft Edge**
- **Brave**
- **Opera**
- **Vivaldi**
- **Arc** и другие браузеры Chromium

Поддерживаются десктопная (`www.youtube.com`) и мобильная веб-версия (`m.youtube.com`) YouTube.

## Установка

### Загрузка распакованного расширения (Chrome, Edge, Brave, Chromium)

1. Клонируйте этот репозиторий или скачайте последний `.zip`-архив со страницы [GitHub Releases](https://github.com/yamixst/i-hate-youtube-shorts/releases):
   ```bash
   git clone https://github.com/yamixst/i-hate-youtube-shorts.git
   ```
2. Откройте `chrome://extensions` (или `edge://extensions` / `brave://extensions`).
3. Включите **Режим разработчика** в правом верхнем углу.
4. Нажмите **Загрузить распакованное расширение** и выберите папку репозитория (или распакованный архив релиза).

## Частые вопросы (FAQ)

### Как убрать или скрыть YouTube Shorts в Chrome?
Установите **I hate YouTube Shorts** из репозитория или архива релиза. Все переключатели включены по умолчанию, поэтому Shorts сразу исчезнут с главной страницы, из поиска и бокового меню.

### Можно ли скрывать Shorts только в отдельных разделах YouTube?
Да. Откройте всплывающее окно расширения и настройте каждый раздел отдельно — например, скройте Shorts на **Главной** и в **Результатах поиска**, оставив их на **Страницах каналов**.

### Блокирует ли расширение прямые ссылки на `youtube.com/shorts`?
Нет. Прямые ссылки на `youtube.com/shorts` продолжают работать, если вы открываете их намеренно, а обычные видео в смешанных полках никогда не скрываются.

### Работает ли расширение в Edge, Brave и на мобильной версии YouTube?
Да. Это стандартное расширение Manifest V3 без внешних зависимостей — оно работает в Chrome, Edge, Brave, Opera, Vivaldi и других браузерах Chromium, а также фильтрует как `www.youtube.com`, так и `m.youtube.com`.

### Отслеживает ли расширение историю просмотров?
Нет. Расширение работает на 100% локально, не делает сетевых запросов, не содержит аналитики или рекламы и сохраняет только ваши настройки переключателей в `chrome.storage.local`.

## Разработка и тестирование

Запустите локальный набор браузерных тестов на базе Chromium (требуются Python 3 и `chromium` / `google-chrome`, либо укажите переменную `CHROME_BIN`):

```bash
python3 tests/run_fixtures.py
```

Рекомендации по разработке приведены в [CONTRIBUTING.md](CONTRIBUTING.md).

## Сборка и релизы

Проверьте манифест, иконки, локализации и правила MV3 CSP и соберите чистый архив для загрузки в Chrome Web Store (`dist/i-hate-youtube-shorts-<version>.zip`):

```bash
python3 scripts/build_release.py
```

Тексты для страницы в магазине, обоснования разрешений и чеклист перед публикацией находятся в [`store/LISTING.md`](store/LISTING.md). Графические материалы в `store/` можно перегенерировать командой:

```bash
python3 scripts/generate_store_assets.py
```

Отправка тега версии, совпадающего с `manifest.json` (например, `v3.0.0`), автоматически запускает тесты, собирает `.zip`-архив и публикует GitHub Release через [`.github/workflows/release.yml`](.github/workflows/release.yml).

## Решение проблем

YouTube периодически меняет разметку страниц. Если Shorts снова начнут появляться, [создайте issue](https://github.com/yamixst/i-hate-youtube-shorts/issues) с описанием проблемы или обновите селекторы в верхней части [`content.js`](content.js).

## Конфиденциальность

Расширение работает полностью локально, не выполняет сетевых запросов и не собирает пользовательские данные. Подробнее см. в [`PRIVACY.md`](PRIVACY.md).

## Лицензия

Распространяется по лицензии [MIT License](LICENSE).

---

*Отказ от ответственности: это независимый проект, который не связан с YouTube или Google LLC, не одобрен и не спонсируется ими.*
