# Hooks 教學

> Hooks 是在 Claude Code 特定時機自動執行的腳本，用來守門、記錄、或注入額外資訊。

---

## 核心概念

```
Claude Code ──stdin JSON──▶ Hook 腳本
             ◀──stdout JSON── Hook 腳本
             ◀──stderr──────── Hook 腳本（只給使用者看，Claude 看不到）
```

| exit code | 意義 |
|-----------|------|
| `0` | 成功，讀取 stdout 的 JSON |
| `2` | **阻擋**這次操作，stderr 內容回饋給 Claude |
| 其他 | 非阻擋錯誤，繼續執行 |

> `exit 1` **不會阻擋**！要阻擋必須用 `exit 2` 或輸出 `permissionDecision: "deny"` JSON。

---

## 26 個 Hook 事件

### Session 層級

| 事件 | 時機 | 可阻擋 |
|------|------|--------|
| `SessionStart` | session 開始 / 繼續 | 否 |
| `Setup` | `--init` / `--maintenance` 啟動 | 否 |
| `SessionEnd` | session 結束 | 否 |

### 每次對話

| 事件 | 時機 | 可阻擋 |
|------|------|--------|
| `UserPromptSubmit` | 送出 prompt 前 | ✅ exit 2 取消 |
| `UserPromptExpansion` | slash 指令展開前 | ✅ |
| `Stop` | Claude 回應完畢 | ✅ exit 2 繼續對話 |
| `StopFailure` | API 錯誤結束 | 否 |

### 工具呼叫（最常用）

| 事件 | 時機 | 可阻擋 |
|------|------|--------|
| `PreToolUse` | 工具執行**前** | ✅ 最重要的守門點 |
| `PermissionRequest` | 出現權限詢問 | ✅ |
| `PermissionDenied` | 工具被 auto mode 拒絕 | 否（可回傳 retry） |
| `PostToolUse` | 工具成功後 | 否 |
| `PostToolUseFailure` | 工具失敗後 | 否 |
| `PostToolBatch` | 一批並行工具全完成後 | ✅ |

### Agent 相關

| 事件 | 時機 |
|------|------|
| `SubagentStart` / `SubagentStop` | 子代理人啟動 / 結束 |
| `TaskCreated` / `TaskCompleted` | task 建立 / 完成 |
| `TeammateIdle` | agent team 成員閒置 |

### 環境

| 事件 | 時機 |
|------|------|
| `InstructionsLoaded` | 載入 CLAUDE.md |
| `ConfigChange` | 設定檔變更 |
| `CwdChanged` | 工作目錄變更 |
| `FileChanged` | 監控的檔案變動 |
| `WorktreeCreate` / `WorktreeRemove` | worktree 建立 / 刪除 |
| `PreCompact` / `PostCompact` | context 壓縮前後 |
| `Notification` | Claude Code 通知 |
| `Elicitation` / `ElicitationResult` | MCP server 要求使用者輸入 |

---

## 5 種 Handler 類型

### 1. command（最常用）

```json
{
  "type": "command",
  "command": "python .claude/hooks/my_hook.py",
  "timeout": 30
}
```

### 2. http（送到 webhook）

```json
{
  "type": "http",
  "url": "http://localhost:8080/validate",
  "headers": { "Authorization": "Bearer $TOKEN" },
  "allowedEnvVars": ["TOKEN"]
}
```

### 3. mcp_tool（呼叫 MCP server）

```json
{
  "type": "mcp_tool",
  "server": "my_server",
  "tool": "security_scan",
  "input": { "file_path": "${tool_input.file_path}" }
}
```

### 4. prompt（讓 Claude 判斷）

```json
{
  "type": "prompt",
  "prompt": "這個指令安全嗎？$ARGUMENTS",
  "model": "claude-haiku-4-5-20251001",
  "timeout": 30
}
```

### 5. agent（啟動子代理人）

```json
{
  "type": "agent",
  "prompt": "驗證這個操作：$ARGUMENTS",
  "timeout": 60
}
```

---

## 設定結構

```json
"hooks": {
  "PreToolUse": [
    {
      "matcher": "Bash",
      "hooks": [
        {
          "type": "command",
          "command": "python .claude/hooks/guard.py",
          "if": "Bash(rm *)",
          "timeout": 30,
          "statusMessage": "檢查指令安全性..."
        }
      ]
    }
  ]
}
```

### Matcher 規則

| Matcher 值 | 行為 |
|-----------|------|
| `""` / `"*"` / 省略 | 匹配全部 |
| 只含字母/數字/底線/`\|` | 精確比對，如 `"Edit\|Write"` |
| 含其他字元 | JavaScript regex，如 `"^mcp__jira__.*"` |

---

## JSON 輸入格式（stdin）

所有事件共有：

```json
{
  "session_id": "abc123",
  "cwd": "/my-project",
  "permission_mode": "default",
  "hook_event_name": "PreToolUse",
  "effort": { "level": "medium" }
}
```

工具事件額外有：

```json
{
  "tool_name": "Bash",
  "tool_input": { "command": "rm -rf /tmp" },
  "tool_use_id": "tu_abc123"
}
```

---

## JSON 輸出格式（stdout）

### 阻擋工具（PreToolUse）

```json
{
  "hookSpecificOutput": {
    "hookEventName": "PreToolUse",
    "permissionDecision": "deny",
    "permissionDecisionReason": "危險指令已被 hook 阻擋"
  }
}
```

`permissionDecision` 值：`"allow"` / `"deny"` / `"ask"` / `"defer"`

### 注入額外 context（PostToolUse）

```json
{
  "hookSpecificOutput": {
    "hookEventName": "PostToolUse",
    "additionalContext": "這個檔案是自動產生的，請改 src/schema.ts"
  }
}
```

### 停止 Claude 繼續處理

```json
{ "continue": false, "stopReason": "建置失敗，請先修復錯誤" }
```

---

## 完整範例腳本

### 阻擋危險指令

```python
# .claude/hooks/guard.py
import sys, json

data = json.loads(sys.stdin.read())
command = data.get("tool_input", {}).get("command", "")

BLOCKED = ["rm -rf", "git push --force", "drop table"]
for pattern in BLOCKED:
    if pattern in command.lower():
        print(json.dumps({
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": f"阻擋危險指令：{pattern}"
            }
        }))
        sys.exit(0)

sys.exit(0)
```

### Session 開始時注入 git 狀態

```python
# .claude/hooks/session_start.py
import sys, json, subprocess

try:
    branch = subprocess.check_output(["git", "branch", "--show-current"], text=True).strip()
    diff = subprocess.check_output(["git", "diff", "--stat", "HEAD"], text=True).strip()
except Exception:
    branch, diff = "unknown", ""

print(json.dumps({
    "hookSpecificOutput": {
        "hookEventName": "SessionStart",
        "additionalContext": f"目前分支：{branch}\n{diff}"
    }
}))
```

---

## 除錯

```
/hooks          ← 在 Claude Code 裡查看所有已設定的 hooks
```

暫時停用：
```json
{ "disableAllHooks": true }
```

除錯訊息用 stderr（不影響 Claude）：
```python
import sys
print("DEBUG:", command, file=sys.stderr)
```

---

## 動手練習

### 練習：記錄所有 Edit 操作

建立 `.claude/hooks/log_edits.py`：
- 只在 `tool_name == "Edit"` 時記錄
- 記錄：時間、檔案路徑、到 `.claude/edit_log.txt`

在 `settings.local.json` 的 `PostToolUse` 加入這個 hook，matcher 設為 `"Edit"`。

<details>
<summary>參考答案</summary>

```python
# .claude/hooks/log_edits.py
import sys, json, datetime
from pathlib import Path

data = json.loads(sys.stdin.read())
if data.get("tool_name") != "Edit":
    sys.exit(0)

file_path = data.get("tool_input", {}).get("file_path", "unknown")
log = Path(".claude/edit_log.txt")
log.parent.mkdir(exist_ok=True)
now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
with open(log, "a", encoding="utf-8") as f:
    f.write(f"[{now}] {file_path}\n")
```

settings.local.json：
```json
"PostToolUse": [{
  "matcher": "Edit",
  "hooks": [{"type": "command", "command": "python .claude/hooks/log_edits.py"}]
}]
```

</details>
