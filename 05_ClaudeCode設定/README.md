# 05 Claude Code 設定

學習如何設定 Claude Code 工具本身的行為：設定層級、模型選擇、權限規則、生命週期 Hook。

---

## 這個資料夾的範圍

「**設定 Claude Code 這個工具怎麼跑**」— 跟 AI API 呼叫參數無關。

| 檔案 | 內容 |
|------|------|
| `settings與permissions.md` | 4 個設定層級、所有 settings 欄位、permissions 語法 |
| `Hooks教學.md` | 26 個 Hook 事件、5 種 handler 類型、JSON stdin/stdout 格式 |
| `../.claude/settings.local.json` | 本專案的實際設定 |
| `../.claude/hooks/*.py` | 本專案的 hook 腳本 |

> **Python AI 參數**（temperature、caching、streaming、thinking）→ 見 [`06_Python_AI設定/`](../06_Python_AI設定/README.md)

---

## 本專案的設定摘要

| 設定 | 值 | 說明 |
|------|-----|------|
| `model` | `claude-sonnet-4-6` | 預設模型 |
| `permissions.allow` | git 唯讀、pip 查詢 | 不詢問直接執行 |
| `permissions.deny` | `rm -rf`、`git push --force` | 永遠阻擋 |
| `hooks.PostToolUse` | `log_tool_use.py` | 記錄所有工具呼叫 |
| `hooks.PreToolUse` | `log_jira_write.py` | Jira 寫入前稽核 |
| `hooks.Stop` | `log_session_end.py` | session 結束加分隔線 |
