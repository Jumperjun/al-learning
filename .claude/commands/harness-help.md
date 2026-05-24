---
description: 解答 Claude Code Harness 相關問題：settings、permissions、hooks、MCP 設定
---

# Harness 問題解答

## 問題

$ARGUMENTS

## 你需要做的事

1. **讀取**以下參考資料（如果相關）：
   - `05_設定與Harness/如何設定AI與Harness.md` — 完整設定教學
   - `05_設定與Harness/如何寫SKILL.md` — Skill 撰寫教學
   - `.claude/settings.local.json` — 本專案的實際設定
   - `.claude/hooks/` — 本專案的 hook 腳本

2. **根據問題類型回答**：

   **如果是設定問題（settings.json）：**
   - 說明應該放在哪個 scope（User/Project/Local）
   - 提供完整可用的 JSON 片段
   - 說明何時生效

   **如果是 Permissions 問題：**
   - 說明 allow/ask/deny 的差別
   - 提供正確的 wildcard 語法（包含 MCP 工具 `mcp__server__.*`）
   - 說明 deny > ask > allow 優先順序

   **如果是 Hooks 問題：**
   - 說明正確的 JSON stdin/stdout 溝通方式（不是環境變數！）
   - 提供完整可執行的 Python hook 腳本
   - 說明 exit 0 vs exit 2 的差別
   - 說明哪個事件可以阻擋（exit 2）哪個不行

   **如果是 Skill 問題：**
   - 說明新版 `.claude/skills/` vs 舊版 `.claude/commands/` 格式
   - 提供完整的 frontmatter 範例
   - 說明 $ARGUMENTS、!`command`、context: fork 的用法

3. **如果問題需要實作**，直接提供可立即使用的程式碼，不要只給說明。

## 回答格式

- 直接回答，不要重複問題
- 程式碼區塊包含完整可執行的內容
- 如果有常見錯誤，順便提醒
