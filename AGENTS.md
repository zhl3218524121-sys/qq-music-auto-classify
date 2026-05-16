# AGENTS.md — QQ音乐自动分类添加脚本（Selenium 网页版）

> 本文档面向 AI 编程助手。阅读者被假设对该项目一无所知。

---

## 项目概述

本项目是一个基于 **Python + Selenium** 的 QQ 音乐（y.qq.com）网页版自动化工具。它通过控制 Chrome 浏览器模拟真人操作，将歌曲逐首搜索并添加到用户指定的歌单中。项目设计为**个人本地使用**，无需部署服务端，不直接调用 QQ 音乐 API，以降低封号风险。

### 核心工作流（4 步）

1. **登录并保存 Cookie**：`01_login_and_save_cookie.py` — 首次使用时手动扫码/密码登录，Cookie 保存至 `qq_cookies.json`，后续复用。
2. **生成分类任务**：`02_generate_tasks.py` — 读取 `分类结果/` 目录下的 `.txt` 或 `.csv` 文件，生成 `tasks.json`。
3. **自动添加歌曲**：`03_auto_add_selenium.py` — 逐首搜索歌曲，点击「添加到歌单」，支持断点续传和浏览器崩溃自动重启。

---

## 技术栈

| 层级 | 技术 |
|------|------|
| 语言 | Python 3.8+ |
| 核心依赖 | `selenium`（浏览器自动化） |
| 辅助依赖 | `webdriver-manager`（README 推荐安装，但代码优先使用本地 `chromedriver.exe`） |
| 浏览器 | Google Chrome + ChromeDriver |
| 数据格式 | JSON（配置、任务、Cookie、进度）、TXT/CSV（歌曲清单） |
| 操作系统 | Windows（代码中查找 `chromedriver.exe`，未做跨平台适配） |

### 依赖安装

```bash
pip install selenium webdriver-manager
# 国内源加速
pip install selenium webdriver-manager -i https://pypi.tuna.tsinghua.edu.cn/simple
```

> ⚠️ 项目**没有** `requirements.txt`、`pyproject.toml`、`setup.py` 等依赖管理文件。如需添加，请保持与上述一致。

---

## 项目结构

```
.
├── 01_login_and_save_cookie.py    # 首次登录脚本（16 行）
├── 02_generate_tasks.py           # 任务生成器（72 行）
├── 03_auto_add_selenium.py        # 主运行脚本（122 行）
├── qq_music_browser.py            # 核心浏览器封装类（488 行）
├── config.json                    # 歌单名称映射配置
├── qq_cookies.json                # 登录态 Cookie（明文存储，含 auth token）
├── tasks.json                     # 生成的任务列表（由 02 生成）
├── progress.json                  # 断点续传进度（last_index / success / failed）
├── failed_songs.json              # 处理失败的歌曲记录
├── README.md                      # 中文使用文档
├── AGENTS.md                      # 本文件
└── 分类结果/                       # 输入数据目录
    ├── 中速流行日常.txt
    ├── 快歌燃曲.txt
    ├── 慢歌治愈.txt
    └── 电子舞曲.txt
```

---

## 各文件职责详解

### `qq_music_browser.py` — 核心引擎

封装了 `QQMusicBrowser` 类，所有浏览器操作均在此实现：

- **反检测措施**：禁用 `AutomationControlled` 标志、覆盖 `navigator.webdriver`、排除 `enable-automation` 开关。
- **ChromeDriver 查找**：优先本地搜索（`.wdm` 缓存 → 脚本目录 → 工作目录 → PATH），不依赖网络下载。
- **Session 保活**：`is_alive()` 检测 + `restart()` 自动重启并重新登录。
- **搜索与匹配**：访问搜索页 → 提取歌曲列表 → 模糊匹配歌名（+10 分）和歌手（+5 分）。
- **添加到歌单**：Hover 歌曲行 → 查找「添加到歌单」按钮 → 点击弹出菜单 → 选择目标歌单。
- **多重容错**：歌曲行、歌名、歌手、添加按钮、弹出框均内置多套 CSS/XPath 选择器，自动降级。
- **调试截图**：`debug=True` 时失败自动保存 `debug_*.png`。

**两种运行模式**：

| 模式 | 触发方式 | 页面延迟 | Hover | 点击 | 菜单 | 确认 |
|------|---------|---------|-------|------|------|------|
| 安全模式（默认） | 无参数 | 4.0s | 2.0s | 3.0s | 1.5s | 2.0s |
| 极速模式 | `--fast` | 2.0s | 0.8s | 1.5s | 0.5s | 1.0s |

### `01_login_and_save_cookie.py`

简单包装：启动浏览器 → 调用 `login()` → 保存 Cookie → 关闭。首次运行时使用。

### `02_generate_tasks.py`

解析 `分类结果/` 下的文件：

- **TXT 格式**：每行 `歌曲名 - 歌手`，支持 `-`、`–`、`—` 三种分隔符；以 `#` 开头的行为注释。
- **CSV 格式**：表头支持 `歌曲名/name/song` 和 `歌手/artist/singer`。
- **排除规则**：跳过 `未分类`、`分类报告` 文件名的文件。
- 输出 `tasks.json`，字段：`name`, `artist`, `playlist`（playlist 取文件名）。

### `03_auto_add_selenium.py`

主运行脚本：

- 读取 `config.json` 中的 `playlists` 白名单，不在白名单中的歌单会被跳过。
- 读取 `tasks.json`，通过 `progress.json` 支持断点续传。
- 每处理一首保存一次进度；`Ctrl+C` 中断时安全保存。
- 全部完成后删除 `progress.json`，失败的歌曲写入 `failed_songs.json`。

---

## 配置说明

### `config.json`

```json
{
  "playlists": {
    "慢歌治愈": "慢歌治愈",
    "中速流行日常": "中速流行日常",
    "快歌燃曲": "快歌燃曲",
    "电子舞曲": "电子舞曲"
  }
}
```

- **Key**：任务文件中的歌单名称（即 `分类结果/` 下的文件名）。
- **Value**：QQ 音乐网页版中实际显示的歌单名称（通常一致，但可映射）。
- 修改此文件可控制哪些歌单会被处理，以及映射到网页上的真实歌单名。

---

## 运行命令

```bash
# 第一步：登录（只需一次）
python 01_login_and_save_cookie.py

# 第二步：生成任务（当 分类结果/ 有变动时执行）
python 02_generate_tasks.py

# 第三步：自动添加（安全模式）
python 03_auto_add_selenium.py

# 第三步：自动添加（极速模式）
python 03_auto_add_selenium.py --fast
```

---

## 开发约定与代码风格

- **编码**：UTF-8，文件头带 `# -*- coding: utf-8 -*-`。
- **语言**：所有注释、打印输出、文档字符串均为**中文**。
- **输出风格**：大量使用 emoji（✅ ❌ ⚠️ 🎵 🔍 等）作为视觉反馈。
- **错误处理**：广泛使用裸 `except:` 捕获异常，追求「不崩溃、继续跑」的鲁棒性。
- **无类型提示**：代码未使用 Python 类型注解。
- **无日志框架**：全程使用 `print()` 输出，无 `logging` 模块。
- **无测试**：项目没有任何单元测试、集成测试或测试框架配置。
- **无版本控制**：当前目录不是 git 仓库。
- **无虚拟环境/包管理**：没有 `requirements.txt`、`Pipfile`、`poetry.lock` 等。

---

## 断点续传机制

- `progress.json` 记录 `last_index`（下一首要处理的索引）、`success`（成功数）、`failed`（失败列表）。
- 每次处理完一首立即写盘，崩溃或中断后可从中断处继续。
- 如需从头开始，手动删除 `progress.json`。
- 全部完成后自动删除 `progress.json`；失败的歌曲写入 `failed_songs.json`。

---

## 常见问题与维护要点

### QQ 音乐网页改版导致选择器失效

这是**最高频的维护场景**。如果大量失败：

1. 打开 `y.qq.com`，搜索一首歌，按 `F12` → `Elements`。
2. 查看以下元素的实际 class/属性：
   - `qq_music_browser.py` 中 `_get_song_items()` 的 `selectors`：歌曲行
   - `_find_best_match()` 的 `name_selectors`：歌名
   - `_find_best_match()` 的 `artist_selectors`：歌手
   - `_find_add_button()` 的 `selectors`：「添加到歌单」按钮
   - `_click_playlist_anywhere()`：弹出菜单中的歌单项
3. 将新的选择器添加到对应列表的**前面**，保留旧选择器作为降级。

### Cookie 过期

- `qq_cookies.json` 通常 3 天到 1 周过期。
- 过期后重新运行 `01_login_and_save_cookie.py` 即可。

### 找不到 chromedriver

- 下载对应 Chrome 版本的 [ChromeDriver](https://chromedriver.chromium.org/downloads)。
- 放到脚本同级目录、工作目录、或系统 PATH 中。

---

## 安全与风险提示

1. **Cookie 明文存储**：`qq_cookies.json` 包含 `qm_keyst`、`qqmusic_key`、`psrf_qqaccess_token`、`uin` 等敏感凭证，以明文 JSON 保存。请勿上传到公开仓库或共享给他人。
2. **反风控**：脚本已固定每首间隔 2 秒（安全模式更长）。不建议修改得更短，否则可能触发反爬。
3. **歌单数量巨大时分批处理**：如果任务上千首，建议分几天跑，降低风险。
4. **无签名/无校验**：代码没有文件完整性校验或签名机制，修改后请自行确认来源。

---

## 扩展与修改建议

- **添加 `requirements.txt`**：建议补充，内容至少包含 `selenium`。
- **去重逻辑**：`tasks.json` 中可能存在同一首歌在不同分类中重复出现的情况，如需去重可在 `02_generate_tasks.py` 中增加逻辑。
- **失败重试**：当前失败歌曲仅记录到 `failed_songs.json`，可扩展一个 `04_retry_failed.py` 专门重试失败列表。
- **跨平台适配**：将 `_find_local_chromedriver()` 中的 `.exe` 扩展名判断改为平台自适应。
- **歌单映射**：`config.json` 的 key→value 映射目前多为 1:1，如需将多个分类文件映射到同一个 QQ 音乐歌单，直接修改 value 即可。
