# AI Learning：MCP + Jira 自動化

## 這是什麼？

這個專案帶你從零學會：
- **MCP（Model Context Protocol）**：讓 Claude 能使用你自訂工具的協議
- **建立 MCP 伺服器**：用 Python 寫一個 Claude 可以呼叫的工具集
- **Jira 自動化**：讓 Claude 直接讀寫你的 Jira，做真實的 PM 工作自動化

---

## 快速開始（10 分鐘）

### 1. 安裝 Python 依賴

```bash
pip install -r requirements.txt
```

### 2. 設定金鑰

```bash
copy .env.example .env
```

用記事本開啟 `.env`，填入：
- `ANTHROPIC_API_KEY`：在 [console.anthropic.com](https://console.anthropic.com) 取得
- `JIRA_URL`、`JIRA_EMAIL`、`JIRA_API_TOKEN`：Jira 設定（見下方說明）

### 3. 跑第一個 MCP Server

```bash
cd 01_MCP基礎/hello_mcp
python server.py
```

看到 `MCP server 啟動中...` 就成功了。

---

## 學習路線

### 第一站：搞懂 MCP 是什麼（`01_MCP基礎/`）

| 檔案 | 學什麼 |
|------|--------|
| `concepts.md` | MCP 協議原理、和一般 API 的差別 |
| `hello_mcp/server.py` | 最小的 MCP server，有 3 個工具 |
| `hello_mcp/test_client.py` | 用 Python 直接呼叫工具，看 JSON 訊息 |

### 第二站：建立 Jira MCP 伺服器（`02_Jira_MCP/`）

| 檔案 | 學什麼 |
|------|--------|
| `README.md` | 如何設定 Jira API Token |
| `server.py` | 完整的 Jira MCP server |
| `tools/issues.py` | 查詢、建立、更新 issues |
| `tools/projects.py` | 列出專案和版本 |
| `tools/sprints.py` | Sprint 查詢和管理 |

### 第三站：實用自動化（`03_自動化範例/`）

| 腳本 | 功能 |
|------|------|
| `daily_report.py` | 每天早上自動摘要昨天的 Jira 活動 |
| `auto_triage.py` | 用 AI 自動分類新進 bug 的優先級 |
| `sprint_summary.py` | 生成 sprint 週報 |

---

## Jira API Token 申請方式

1. 登入 [id.atlassian.com](https://id.atlassian.com)
2. 點「Security」→「Create and manage API tokens」
3. 「Create API token」→ 命名（例如 `claude-mcp`）→ 複製 token
4. 填入 `.env` 的 `JIRA_API_TOKEN`

---

## 讓 Claude Code 使用 Jira MCP

專案包含 `.claude/settings.local.json`，已設定好 MCP server 路徑。  
在專案目錄執行 `claude` 後，Claude 就能直接說「查一下我的 Jira sprint」。

---

## 依賴套件

```
mcp>=1.0.0          # MCP Python SDK
anthropic>=0.40.0   # Claude API
requests>=2.31      # HTTP 請求（Jira API）
python-dotenv>=1.0  # 讀取 .env
rich>=13.0          # 終端機美化
```
