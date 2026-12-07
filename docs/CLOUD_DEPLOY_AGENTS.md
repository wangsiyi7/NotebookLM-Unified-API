<div align="center">

<img src="./assets/banner-zh.svg" alt="NotebookLM Unified API" width="100%"/>

<p>
  <strong>简体中文</strong> &nbsp;|&nbsp; <a href="CLOUD_DEPLOY_AGENTS.en.md">English</a>
  &nbsp;&nbsp;·&nbsp;&nbsp;
  <a href="../README.md">← 返回仓库主页</a>
</p>

<h1>多平台 Agent 接入与一键云端部署指南</h1>

<p>一次部署，让 <strong>ChatGPT Custom GPT / <code>.bot</code></strong>、<strong>Gemini Web Connectors</strong>、<strong>Claude / Cursor / Antigravity</strong>、<strong>Coze / Dify / n8n</strong> 全部获得 NotebookLM 完整能力（笔记本 CRUD、网页/文本/200 MiB Base64 文件上传、引用问答与 Studio 音视频生成）。</p>

</div>

---

## 第一步：10 秒导出你的个人内测 OAuth 云端环境变量

云端容器（Render / Railway / Fly.io / Docker）没有本机文件目录。只要你曾在本机运行过一次 `nlm-api auth-oauth --client-secret ./client_secret.json`，运行下面命令即可生成可直接粘贴到任何云平台的 Base64 环境变量：

```bash
# 先以脱敏模式检查本机凭据是否齐全
nlm-api export-cloud-env

# 确认无误后打印完整 Base64 值（仅在你自己的私密终端查看并粘贴到云平台 Secret 中）
nlm-api export-cloud-env --reveal
```

容器启动时会自动把 `NLM_API_CLIENT_SECRET_B64` 与 `NLM_API_OAUTH_TOKEN_B64` 解码落盘到 `/data` 并自动填充 `project_id`，**完全无需 SSH 手动传文件**。

---

## 第二步：任选一种云端 / 公网 HTTPS 部署方式

### 方案 A：零成本免绑卡 60 秒公网直连（Cloudflare Quick Tunnel，推荐优先体验）

无需任何海外信用卡，直接在自己电脑上把本地网关映射成公网 HTTPS 域名：

```bash
# 1. 设置强随机 API Key 并启动网关
# PowerShell:
$env:NLM_API_KEY="replace-with-a-strong-random-secret"
nlm-api serve --host 127.0.0.1 --port 8788

# 2. 另开一个终端，使用免费 cloudflared 获得公网 HTTPS 域名
cloudflared tunnel --url http://127.0.0.1:8788
```

或者直接用 Docker Compose 一键同时拉起网关与 Cloudflare 隧道：

```bash
docker compose --profile tunnel up -d
```

### 方案 B：Render.com 一键云端免费托管（免信用卡 Blueprint）

仓库根目录已内置 [`render.yaml`](../render.yaml) 与 [`Dockerfile`](../Dockerfile)：

1. Fork 本仓库到你的 GitHub 账号。
2. 登录 [Render Dashboard](https://dashboard.render.com/) → **New +** → **Blueprint** → 选择你 Fork 的仓库。
3. 在环境变量面板粘贴第 1 步生成的：
   - `NLM_API_KEY`（Render 会自动帮你生成随机密钥）
   - `NLM_API_CLIENT_SECRET_B64`
   - `NLM_API_OAUTH_TOKEN_B64`
   - `NLM_API_PROJECT_ID`
4. 等待约 2 分钟构建完成，访问 `https://<你的域名>/v1/health` 返回 `{"status":"ok"}` 即上线成功！

### 方案 C：Railway / Fly.io / 自有 VPS Docker

- **Railway**：仓库根目录内置 [`railway.toml`](../railway.toml)，New Project → Deploy from GitHub Repo，填入上述 4 个环境变量即可自动绑定 `$PORT`。
- **Fly.io**：仓库根目录内置 [`fly.toml`](../fly.toml)，执行 `fly launch --no-deploy` → `fly secrets set NLM_API_KEY=... NLM_API_CLIENT_SECRET_B64=... NLM_API_OAUTH_TOKEN_B64=...` → `fly deploy`。
- **自有服务器 Docker**：`docker compose up -d` 即可在 `8788` 端口运行，前置 Nginx / Caddy 自动签发 HTTPS。

---

## 第三步：全平台 Agent 一键对接

部署拿到公网 HTTPS 地址（下文记作 `https://YOUR_DOMAIN`）后，网关已经原生为你生成了所有主流 Agent 的导入协议，也可运行 `nlm-api agent-export --base-url https://YOUR_DOMAIN` 一键导出到本地文件夹：

### 1. ChatGPT Custom GPT / `.bot`（OpenAPI 3.1.0 Actions）

1. 打开 ChatGPT → **Explore GPTs** → **Create**（或你的 `.bot` Actions 配置页）→ **Configure** → **Actions** → **Create new action**。
2. 点击 **Import from URL**，填入网关自动生成的专属 OpenAPI 地址：
   ```text
   https://YOUR_DOMAIN/v1/agents/openapi-chatgpt.json
   ```
   > 该 Schema 精简为 12 个全能力端点（远低于 ChatGPT 30 接口上限），已为所有只读接口标注 `x-openai-isConsequential: false` 减少弹窗确认，涵盖 `listNotebooks`、`createNotebook`、`listSources`、`addUrlSource`、`addTextSource`、`uploadFileBase64`、`askNotebook`、`generateStudio`、`callOfficialMcp` 等全部核心能力。
3. 点击 **Authentication** → 选 **API Key** → Auth Type 选 **Bearer** → 填入你的 `NLM_API_KEY`。
4. 打开 `https://YOUR_DOMAIN/v1/agents/manifests`，复制 `chatgpt_gpt_bot.chatgpt_bot_instructions` 粘贴到 GPT 的 **Instructions** 即可开始对话！

### 2. Gemini Web Connected Apps（免 OAuth 密钥路径 Remote MCP）

网关原生实现了符合 Gemini Web Connector 规范的 **Streamable HTTP MCP**，采用 **2 个粗粒度聚合工具**（`nlm_read` 严格标记 `readOnlyHint: true`、`nlm_write` 标记 `readOnlyHint: false`），并让 `/.well-known/oauth-*` 返回干净的 `404`（避免 RFC 9728 OAuth 握手冲突）：

- 打开 `gemini.google.com/customize/connectors` → 添加自定义 MCP Server
- 填入密钥路径直连地址（将 `<YOUR_NLM_API_KEY>` 替换为你的 `NLM_API_KEY`）：
  ```text
  https://YOUR_DOMAIN/s/<YOUR_NLM_API_KEY>/mcp
  ```
- 全程最多仅需对 `nlm_read` 点 1 次“始终允许”，即可畅通执行查询、列本、查来源、提问等全部只读操作。

### 3. Claude / Cursor / Windsurf / Antigravity（云端 Remote MCP）

在客户端的 Remote MCP 配置中填入：

```json
{
  "mcpServers": {
    "notebooklm-unified-cloud": {
      "url": "https://YOUR_DOMAIN/mcp",
      "headers": {
        "Authorization": "Bearer <YOUR_NLM_API_KEY>"
      }
    }
  }
}
```

### 4. Coze（扣子）/ Dify / FastGPT / n8n

- **插件 / 工具导入**：直接导入 OpenAPI URL `https://YOUR_DOMAIN/v1/agents/openapi-chatgpt.json`。
- **鉴权请求头**：`Authorization: Bearer <YOUR_NLM_API_KEY>`（或 `X-API-Key: <YOUR_NLM_API_KEY>`）。

---

## 安全提醒

- 公网部署时**务必设置高强度随机 `NLM_API_KEY`**。
- `GET /v1/agents/openapi-chatgpt.json` 与 `GET /v1/agents/manifests` 仅输出脱敏后的占位符模板，绝不会暴露你真实的 `NLM_API_KEY` 或 Google OAuth Token。
- 若使用 `POST /v1/ask` 或 `POST /v1/studio/generate`（Channel 2），可在 `Dockerfile` 中将 `pip install ".[mcp]"` 改为 `pip install ".[all]"` 并挂载对应的会话缓存卷。
