# 16 Subagents（子代理人）

讓 Claude 把任務委派給專門的 AI 助手，各自有獨立的 context、工具限制、甚至不同 model。

---

## 這個資料夾的範圍

| 檔案 | 內容 |
|------|------|
| `Subagents教學.md` | 內建 subagent、自訂 subagent、frontmatter 欄位、費用控制 |
| `範例/` | 實際可用的 subagent 定義檔 |

---

## 為什麼需要 Subagents？

**沒有 Subagent：**
你問 Claude「幫我找出專案裡所有 TODO」
→ Claude 讀了 100 個檔案的內容全塞進主對話
→ context 爆炸，後面的回答品質下降

**有 Subagent：**
Claude 把「搜尋 TODO」委派給 Explore subagent
→ Explore 在自己的 context 裡讀完所有檔案
→ 只把結果摘要回傳給主對話
→ 主對話 context 保持乾淨

---

## 快速開始

```bash
# 在 Claude Code 裡輸入
/agents

# 或手動建立
mkdir -p .claude/agents
# 建立 .claude/agents/code-reviewer.md
```
