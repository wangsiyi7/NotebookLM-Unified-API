<div align="center">

<img src="./assets/banner-zh.svg" alt="NotebookLM Unified API" width="100%"/>

<p>
  <strong>简体中文</strong> &nbsp;|&nbsp; <a href="QUICKSTART_BEGINNER.en.md">English</a>
  &nbsp;&nbsp;·&nbsp;&nbsp;
  <a href="../README.md">← 返回仓库主页</a>
</p>

<h1>小白零基础 5 步上手指南（官方个人内测 API 版）</h1>

<p><strong>无需 Gemini Enterprise / Workspace 企业账号！</strong> Google 官方在 2026 年 11 月开放的 <code>notebook.googleapis.com</code> Public Preview <strong>面向普通个人 Gmail 免费开放</strong>。不用写代码，复制下面几步即可跑通官方内测 API + 可视化 Swagger 网页台。</p>

</div>

---

## 0. 你只需要准备什么？

- 一台能联网的电脑（Windows / macOS / Linux 均可）
- **Python 3.11 或以上版本**（终端输入 `python --version` 可检查）
- 一个**普通的个人免费 Gmail 账号**（注意：官方内测期主要面向消费级个人 Gmail，不需要企业 Workspace 或付费 Enterprise 许可）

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

## 第 2 步：初始化并一键探测官方个人内测服务

```bash
nlm-api init
nlm-api probe
```

- `nlm-api init` 会在你的用户目录 `~/.notebooklm_unified_api/` 自动创建独立配置目录和 `config.json`（所有凭据只留存在你本机，绝不会写入代码仓库）。
- `nlm-api probe` 会直接向 Google 官方个人内测接口发包探测：

| 通道 | 常见健康返回值 | 这代表什么？ |
| :--- | :--- | :--- |
| **Official REST (`notebook.googleapis.com/v1`)** | `HTTP 401` | **正常连通**！说明你的网络已成功触达官方个人内测 REST 网关，只差第 3 步 OAuth 登录。 |
| **Official MCP (`notebook.googleapis.com/mcp`)** | `HTTP 200 OK` | **完全打通**！会自动对比 `protocol_snapshots/official_mcp_baseline.json`（7 个官方工具），确认上游协议无漂移。 |

> **如果你在国内使用代理**：可以设置环境变量 `NLM_API_PROXY=http://127.0.0.1:7890`（替换为你的本地代理端口），或者执行 `nlm-api init --proxy http://127.0.0.1:7890`。

---

## 第 3 步：4 分钟开通官方个人内测 Gemini Notebook API（免企业版）

这是很多人最容易踩坑的地方：**不要**去开 `Discovery Engine API`（那是 Gemini Enterprise 企业版用的），个人免费账号请严格按下面 **4 + 1 步**操作：

1. **创建 1 个免费的个人 Google Cloud 项目**  
   打开 [https://console.cloud.google.com/projectcreate](https://console.cloud.google.com/projectcreate)，新建一个项目并记下 **Project ID**（只需要 1 个免费项目，就可以同时服务你的多个个人 Gmail 账号）。

2. **启用 Gemini Notebook API（`notebook.googleapis.com`）**  
   确认左上角选中了刚才的项目，直接打开链接并点击 **启用 / Enable**：  
   [https://console.cloud.google.com/apis/library/notebook.googleapis.com](https://console.cloud.google.com/apis/library/notebook.googleapis.com)

3. **配置 OAuth 同意屏幕并添加你的个人 Gmail 为测试用户（关键！）**  
   打开 [https://console.cloud.google.com/auth/audience](https://console.cloud.google.com/auth/audience)：  
   - 若提示创建 Branding：应用名称随便填（如 `NotebookLM Gateway`），邮箱填你自己的个人 Gmail，受众（Audience）选 **External（外部）**。  
   - 保持 **Testing（测试中）** 状态即可，**不需要提交 Google 官方审核**！  
   - 在 **Test users（测试用户）** 点击 **Add users**，把你准备使用的**个人 Gmail 邮箱**加进去。

4. **创建“桌面应用” OAuth 凭据并一键导入授权**  
   打开 [https://console.cloud.google.com/auth/clients](https://console.cloud.google.com/auth/clients) → **Create Client（创建客户端）** → 应用类型选 **Desktop app（桌面应用）** → 点击 **Download JSON** 下载到本地（例如 `client_secret.json`）。  
   然后执行这一条命令即可自动保存密钥、提取 `project_id` 并弹出浏览器完成授权：

   ```bash
   nlm-api auth-oauth --client-secret /你的路径/client_secret.json
   ```

   > 授权后 `refresh_token` 会持久化在 `~/.notebooklm_unified_api/tokens/oauth_default.json` 中并自动续期，彻底告别 Cookie 过期烦恼。

5. **首调必做初始化（防止返回 `404 NOT_FOUND`）**  
   官方说明：任何个人 Google 账号在首次通过 API 调用前，必须在浏览器里登录并打开过一次 NotebookLM 网页端：  
   👉 [https://notebooklm.google.com/](https://notebooklm.google.com/)（或 [https://notebook.google.com/](https://notebook.google.com/)）

---

## 第 4 步：启动服务，直接在网页上可视化调用

```bash
nlm-api serve --host 127.0.0.1 --port 8788
```

现在打开浏览器访问：

> **可视化交互控制台（Swagger UI）**：`http://127.0.0.1:8788/docs`

在网页里直接鼠标点选试用，**完全零代码**：

1. 找到 `GET /v1/probe` → 点 **Try it out** → **Execute**，确认官方 REST + MCP 就绪。
2. 找到 `POST /v1/notebooks` → 传入 `{"title": "我的第一个个人内测笔记本"}` → **Execute** 一键建本。
3. 找到 `POST /v1/sources/url` → 把任意文章或网页 URL 喂进笔记本（上传 PDF/音视频等大文件则走 `POST /v1/device/upload-raw`，最高支持 **200 MiB**）。
4. 若你同时安装了自研问答/Studio 通道 `pip install "notebooklm-unified-api[ch2]"`，找到 `POST /v1/ask` 即可直接向笔记本提问（个人内测官方接口当前专注笔记本与来源 CRUD，问答与 Studio 音视频由 Channel 2 无缝补位）。

---

## 第 5 步（加分项）：一键检查更新与协议漂移监测

```bash
# 检查 GitHub Releases 新版本，且实时比对官方 notebook.googleapis.com/mcp 工具是否新增变动
nlm-api check-update

# 确认需要升级后一键升级
nlm-api update --apply
```

---

## 常见新手排障 FAQ

<details>
<summary><strong>1. 为什么调用官方 API 报错 <code>HTTP 404 NOT_FOUND</code>？</strong></summary>

九成是因为这个 Gmail 账号**还没在浏览器里登录打开过一次 NotebookLM 网页端**。请用对应账号访问一次 `https://notebooklm.google.com/` 完成账号空间初始化后再试即可。

</details>

<details>
<summary><strong>2. 为什么返回 <code>HTTP 403</code> 或提示没有权限？</strong></summary>

请按这 3 项核对：
1. 确认在 Google Cloud 启用的是 `notebook.googleapis.com`（Gemini Notebook API），而不是 Enterprise / Discovery Engine；
2. 确认在 OAuth 同意屏幕的 **Test users** 里加入了你当前登录授权的 Gmail；
3. 确认账号是普通个人 Gmail（Public Preview 期暂不支持 Workspace 域账号）。

</details>

<details>
<summary><strong>3. 如何安全开放给局域网里的 ESP32 或手机使用？</strong></summary>

启动前设置环境变量 `NLM_API_KEY` 再绑定 `0.0.0.0`：
- Windows PowerShell: `$env:NLM_API_KEY="your-strong-secret-key"`
- macOS / Linux: `export NLM_API_KEY="your-strong-secret-key"`
设置后除 `/v1/health` 外的所有路由均要求携带 `X-API-Key` 或 `Authorization: Bearer`。

</details>

<details>
<summary><strong>4. 终端提示找不到 <code>nlm-api</code> 命令怎么办？</strong></summary>

改用 Python 模块方式运行即可，效果完全一致：
```bash
python -m notebooklm_unified_api.cli serve
```

</details>
