---
description: 對目前 git diff 做 code review，輸出結構化 Markdown 報告
allowed-tools:
  - Read
  - Bash
---

# Code Review

## 待審查的改動

!`git diff HEAD`

## 近期提交紀錄

!`git log --oneline -5`

---

請做 code review，檢查以下四個面向：

1. **Bug 風險** — 是否有邏輯錯誤或未處理的邊界條件？
2. **安全性** — 是否有 injection、硬編碼機密或不安全操作？
3. **效能** — 是否有明顯的效能問題？
4. **可讀性** — 命名是否清晰？是否需要拆分函數？

每個問題列出：**檔案:行號** + **問題描述** + **建議修法**。
如果沒有問題，說「這次改動看起來沒問題」。
