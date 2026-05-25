# 07 Skill 教學

學習如何為 Claude Code 撰寫自訂的斜線指令（Skill）。

## 這個資料夾有什麼

| 檔案 | 學什麼 |
|------|--------|
| `教學：從零學會寫SKILL.md` | 完整教學，從最簡單到進階全覆蓋 |
| `範例/01_基礎型.md` | 最簡單的 Skill，學習 `$ARGUMENTS` |
| `範例/02_動態注入.md` | 用 `` !`command` `` 自動帶入 git diff |
| `範例/03_純Shell執行.md` | `disable-model-invocation`，不叫 Claude 直接跑 |
| `範例/04_子代理人.md` | `context: fork`，獨立對話不污染主線 |
| `練習題目.md` | 3 個動手練習 + 解答 |

## 已建立的 Skills（可直接使用）

這些 skill 放在 `.claude/skills/`，在 Claude Code 裡直接用：

| 指令 | 功能 |
|------|------|
| `/summarize-file <路徑>` | 摘要任意檔案的結構與內容 |
| `/review-changes` | 對目前 git diff 做 code review |
| `/run-tests` | 直接執行 pytest（不叫 Claude） |
| `/security-audit` | 在獨立 context 做完整安全掃描 |

## 快速開始

在 `al-learning/` 根目錄執行 `claude`，輸入：

```
/summarize-file 01_MCP基礎/hello_mcp/server.py
```

看 Claude 如何按照你的 skill 定義來工作。
