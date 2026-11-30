<div align="center">

<img src="./assets/banner-zh.svg" alt="NotebookLM Unified API" width="100%"/>

<p>
  <strong>简体中文</strong> &nbsp;|&nbsp; <a href="QUICKSTART_BEGINNER.en.md">English</a>
  &nbsp;&nbsp;·&nbsp;&nbsp;
  <a href="../README.md">← 返回仓库主页</a>
</p>

<h1>小白零基础 5 步上手指南</h1>

<p>不需要写一行代码。只要会复制粘贴几条命令，就能在本地启动带可视界面的 NotebookLM API 网关，直接用浏览器测试与接入任何应用。</p>

</div>

---

## 0. 你只需要准备什么？

- 一台能联网的电脑（Windows / macOS / Linux 均可）
- **Python 3.11 或以上版本**（终端输入 `python --version` 可检查）
- 一个用于登录 NotebookLM 的 Google 账号（如果要跑自研自动化通道，或拥有 Google Cloud 项目以使用官方 API）

---

## 第 1 步：安装 NotebookLM Unified API

打开终端（Windows 可按 `Win + R` 输入 `powershell` 回车），运行下面这行命令：

```bash
pip install "notebooklm-unified-api[all]"
```

> **提示**：如果你是从 GitHub 下载了源码，也可以在项目目录里执行：
> ```bash
> pip install -e ".[all]"
> ```

安装完成后，你会获得 `nlm-api` 和 `nlm-api-mcp` 两个开箱即用的命令行工具。

---

## 第 2 步：初始化并体检环境

```bash
nlm-api init
nlm-api doctor
```

- `nlm-api init` 会在你的用户目录 `~/.notebooklm-unified-api/` 自动创建独立配置目录和 `config.json`（所有凭据只留存在你本机，绝不会写入代码仓库）。
- `nlm-api doctor` 会逐项检查你的 Python 依赖、网络代理、官方 API 配置和浏览器自动化引擎是否就绪。

---

## 第 3 步：一键探测 Google 官方连通性

无需配置任何密钥，先测一下你的网络环境能否连上 Google NotebookLM 官方服务端：

```bash
nlm-api probe
```

你会看到类似下面的探测反馈（完全正常）：

| 通道 | 常见健康返回值 | 这代表什么？ |
| :--- | :--- | :--- |
| **Official REST** | `HTTP 401` | **正常连通**！说明你的网络已成功触达 Google 官方网关，只差 OAuth 登录授权。 |
| **Official MCP** | `HTTP 200 OK` | **完全打通**！并会自动对比 `protocol_snapshots/official_mcp_baseline.json`（7 个官方工具），确认上游协议无漂移。 |

> **如果你在国内使用代理**：可以设置环境变量 `NLM_API_PROXY=http://127.0.0.1:7890`（替换为你的本地代理端口），或者写进 `~/.notebooklm-unified-api/config.json`。

---

## 第 4 步：4 步拿到 Google OAuth 授权（仅官方通道需要）

如果你想直接调用官方 Enterprise API（`Channel 1`），只需在 Google Cloud 控制台完成一次桌面端授权：

1. 打开 [Google Cloud Console](https://console.cloud.google.com/)，选择或新建一个项目，在 **API 和服务 → 启用 API 和服务** 中开启 **Discovery Engine API**（NotebookLM Enterprise 所属接口）。
2. 进入 **API 和服务 → OAuth 同意屏幕**，选择外部/内部并把你自己的 Google 账号添加到测试用户。
3. 进入 **API 和服务 → 凭据 → 创建凭据 → OAuth 客户端 ID**，应用类型选 **桌面应用（Desktop app）**，下载生成的 JSON 文件（例如 `client_secret.json`）。
4. 在终端执行一次交互登录：

```bash
nlm-api auth-oauth --client-secret /你的路径/client_secret.json
```

浏览器会弹出 Google 授权窗口，点击“允许”即可。此后 Token 会安全缓存在你本机配置目录中，支持自动刷新，不必每次重复登录。

> **只想先免官方凭据体验？** 如果你本地装有自研浏览器自动化池（`Channel 2` / `[ch2]`），`Channel 2` 不需要 Google Cloud 项目即可直接驱动 `ask` 和音视频 Studio 生成。

---

## 第 5 步：启动服务，直接在网页上可视化调用

执行下面这行命令启动网关服务：

```bash
nlm-api serve --host 127.0.0.1 --port 8788
```

现在打开浏览器，访问这个地址：

> **可视化交互控制台（Swagger UI）**：`http://127.0.0.1:8788/docs`

在网页里你可以直接鼠标点击试用所有功能，**完全零代码**：

1. 找到 `GET /v1/probe` → 点 **Try it out** → 点 **Execute**，实时看上游通道状态。
2. 找到 `POST /v1/notebooks` → 传入 `{"title": "我的第一个笔记本"}` → 点 **Execute** 一键建本。
3. 找到 `POST /v1/sources/url` → 把任意文章或网页 URL 喂进笔记本。
4. 找到 `POST /v1/ask` → 直接向刚建好的笔记本提问并拿到带引用的回答。

---

## 第 6 步（加分项）：一键检查更新与安全升级

想紧跟上游最新能力和官方协议兼容补丁，只需两条命令：

```bash
# 检查 GitHub Releases 是否有新版本，且自动探测官方 MCP 工具是否发生增删变动
nlm-api check-update

# 确认需要升级后，一键自动拉取并安装新版（支持通过环境变量设置 API Key 保护接口）
nlm-api update --apply
```

---

## 常见新手疑问解答

<details>
<summary><strong>1. 如果我只想在浏览器里“网页试玩”，不想被别人乱连我的端口怎么办？</strong></summary>

默认 `--host 127.0.0.1` 仅允许本机访问。如果你需要放到局域网让 ESP32 或手机接入，启动前设置环境变量：
- Windows PowerShell: `$env:NLM_API_KEY="your-strong-secret-key"`
- macOS / Linux: `export NLM_API_KEY="your-strong-secret-key"`
设置后，除 `/v1/health` 之外的所有路由都会强制要求携带 `X-API-Key` 或 `Authorization: Bearer`。

</details>

<details>
<summary><strong>2. 报错提示找不到 <code>nlm-api</code> 命令？</strong></summary>

说明 Python 的 `Scripts` 目录尚未加入系统 `PATH`。最稳妥的跨平台启动方式是直接通过 Python 模块调用：
```bash
python -m notebooklm_unified_api.cli serve
```

</details>

<details>
<summary><strong>3. 为什么没有 <code>Channel 1</code> 的企业项目 ID，还能用吗？</strong></summary>

可以：`GET /v1/health`、`GET /v1/capabilities`、`GET /v1/probe`、`GET /v1/system/check-update` 无需企业 ID；而需要读写笔记本和提问时，你可以任选 **Channel 1 官方凭据** 或 **Channel 2 本地浏览器池（`[ch2]`）**。

</details>
