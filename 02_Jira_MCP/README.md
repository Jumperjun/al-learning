# Jira MCP 伺服器

這個 MCP server 讓 Claude 能夠直接操作你的 Jira。

## 設定步驟

### 1. 準備 Jira API Token

1. 前往 [Atlassian API Token 頁面](https://id.atlassian.com/manage-profile/security/api-tokens)
2. 點「Create API token」
3. 名稱填 `claude-mcp`，複製產生的 token
4. 記下你的 Jira 網址（例如 `https://myteam.atlassian.net`）

### 2. 設定 .env

在專案根目錄的 `.env` 填入：
```
JIRA_URL=https://yourcompany.atlassian.net
JIRA_EMAIL=your@email.com
JIRA_API_TOKEN=your_token_here
```

### 3. 安裝依賴

```bash
pip install -r requirements.txt
```

### 4. 測試連線

```bash
python test_connection.py
```

---

## 使用方式

### 方式 A：透過 Claude Code（推薦）

在專案根目錄執行 `claude`，這個 server 已設定在 `.claude/settings.local.json`，
Claude 就能直接操作 Jira。

試試對 Claude 說：
- 「列出我的 Jira 專案」
- 「查詢 PROJECT-123 這個 issue」
- 「幫我建立一個新的 bug issue，標題是 '登入頁面無法顯示'」
- 「列出目前 sprint 中所有 In Progress 的 tickets」

### 方式 B：直接執行（測試用）

```bash
python server.py
```

---

## 工具列表

| 工具名稱 | 功能 |
|---------|------|
| `list_projects` | 列出所有 Jira 專案 |
| `get_issue` | 取得指定 issue 的詳細資訊 |
| `search_issues` | 用 JQL 查詢 issues |
| `create_issue` | 建立新的 issue |
| `update_issue` | 更新 issue 的欄位 |
| `add_comment` | 新增留言到 issue |
| `list_sprints` | 列出專案的 sprints |
| `get_sprint_issues` | 取得 sprint 中的 issues |

---

## JQL 查詢範例

JQL（Jira Query Language）是查詢 Jira 的語法，Claude 會自動幫你產生。
以下是一些常用範例：

```
# 我負責的所有未完成 issues
assignee = currentUser() AND status != Done

# 特定專案的高優先級 bug
project = "PROJ" AND issuetype = Bug AND priority = High

# 本週建立的 issues
created >= startOfWeek()

# 目前 sprint 的所有 issues
sprint in openSprints()
```
