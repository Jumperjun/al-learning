# Settings 與 Permissions

> 設定 Claude Code 工具本身的行為：用哪個模型、允許哪些指令、禁止哪些操作。

---

## 一、四個設定層級（Scope）

| 層級 | 檔案位置 | 影響範圍 | commit 進 git？ |
|------|---------|---------|----------------|
| **Managed** | 系統管理員部署 | 所有使用者 | 否 |
| **User** | `~/.claude/settings.json` | 你的所有專案 | 否 |
| **Project** | `.claude/settings.json` | 專案所有協作者 | ✅ |
| **Local** | `.claude/settings.local.json` | 只有你，這個專案 | 否 |

**優先順序（高→低）：** Managed → 命令列參數 → Local → Project → User

**Permission rules 例外：** 所有層級的 allow/deny **合併生效**，不是覆蓋。

Windows 上 `~/.claude` = `%USERPROFILE%\.claude`

---

## 二、settings.json 常用欄位

### 模型與思考

```json
{
  "model": "claude-sonnet-4-6",
  "availableModels": ["sonnet", "haiku"],
  "effortLevel": "high",
  "alwaysThinkingEnabled": false,
  "showThinkingSummaries": false
}
```

| 欄位 | 說明 | 可用值 |
|------|------|--------|
| `model` | 預設模型 | `claude-sonnet-4-6`、`claude-opus-4-7`、`claude-haiku-4-5-20251001` |
| `effortLevel` | 跨 session 保留的 effort 等級 | `"low"` / `"medium"` / `"high"` / `"xhigh"` |
| `alwaysThinkingEnabled` | 預設開啟 extended thinking | `true` / `false` |

### 介面行為

```json
{
  "editorMode": "vim",
  "language": "zh-TW",
  "defaultShell": "powershell",
  "cleanupPeriodDays": 30,
  "autoMemoryEnabled": true
}
```

### Git 與提交行為

```json
{
  "includeCoAuthoredBy": true    // commit 自動加 "Co-Authored-By: Claude" 行
}
```

### 隱私

```json
{
  "disableTelemetry": false      // true = 關閉使用資料回傳（預設 false）
}
```

### 環境變數注入

```json
{
  "env": {
    "NODE_ENV": "development",
    "MY_FLAG": "1"
  }
}
```

所有 Claude Code 啟動的子行程都會帶這些環境變數。

### 沙盒（macOS / Linux / WSL2）

```json
{
  "sandbox": {
    "enabled": true,
    "filesystem": {
      "denyRead": ["~/.aws/credentials"],
      "denyWrite": ["/etc"]
    },
    "network": {
      "allowedDomains": ["github.com", "*.npmjs.org"]
    }
  }
}
```

---

## 三、Permissions 語法

### 三種規則

```json
"permissions": {
  "allow": ["Bash(git *)"],     // 自動允許，不詢問
  "ask":   ["Bash(npm *)"],     // 每次詢問
  "deny":  ["Bash(rm -rf *)"]   // 永遠拒絕
}
```

優先順序：**deny > ask > allow**

---

### 規則語法速查

| 寫法 | 意義 |
|------|------|
| `"Bash"` | 所有 Bash 指令 |
| `"Read"` | 所有檔案讀取 |
| `"Bash(npm run build)"` | 精確比對這個指令 |
| `"Bash(npm *)"` | npm 開頭的所有指令 |
| `"Bash(git * main)"` | git + 任意動作 + main |
| `"Read(./src/**/*.ts)"` | src 下所有 .ts 檔 |
| `"mcp__jira__.*"` | jira server 所有工具（regex，要加 `.*`） |
| `"mcp__jira__create_issue"` | 只有 create_issue |

> **注意**：`*` 前有空格時要求詞的邊界。
> `"Bash(ls *)"` 匹配 `ls -la` 但不匹配 `lsof`。

---

### Permission Modes

用 `/config` 或命令列 `--permission-mode` 切換：

| 模式 | 說明 | 適用場景 |
|------|------|---------|
| `default` | 首次使用每個工具前詢問 | 一般開發 |
| `acceptEdits` | 自動接受檔案編輯 | 信任的環境 |
| `plan` | 只讀，不能執行寫入或 shell | 安全檢視 |
| `auto` | 背景安全檢查後自動允許 | 進階使用者 |
| `dontAsk` | 自動拒絕，除非有 allow 規則 | 受限環境 |
| `bypassPermissions` | 跳過所有詢問 | 隔離容器 |

---

## 四、完整範例（本專案）

```json
{
  "$schema": "https://json.schemastore.org/claude-code-settings.json",
  "model": "claude-sonnet-4-6",

  "permissions": {
    "allow": [
      "Read",
      "Bash(python --version)",
      "Bash(python -m pip*)",
      "Bash(pip list*)",
      "Bash(git status)",
      "Bash(git diff*)",
      "Bash(git log*)",
      "Bash(git branch*)"
    ],
    "deny": [
      "Bash(rm -rf*)",
      "Bash(git push --force*)",
      "Bash(git reset --hard*)",
      "Bash(git clean -f*)"
    ]
  }
}
```

---

## 五、動手練習

### 練習：加入沙盒設定

在 `settings.local.json` 加入：
- 禁止讀取 `.env` 檔案
- 只允許對外連到 `api.anthropic.com`

<details>
<summary>參考答案</summary>

```json
{
  "sandbox": {
    "enabled": true,
    "filesystem": {
      "denyRead": ["./.env", "./.env.*"]
    },
    "network": {
      "allowedDomains": ["api.anthropic.com"]
    }
  }
}
```

</details>
