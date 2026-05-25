# 15 Memory 系統

Claude Code 跨 session 記住東西的兩套機制：
你寫的 CLAUDE.md 規則 + Claude 自己記的 Auto Memory。

---

## 這個資料夾的範圍

| 檔案 | 內容 |
|------|------|
| `Memory系統教學.md` | CLAUDE.md 完整語法、.claude/rules/、Auto Memory、CLAUDE.local.md |

---

## 為什麼需要 Memory 系統？

沒有 Memory：每次開新 session，Claude 忘記一切，你要重新解釋

有 Memory：
- Claude 知道這個專案用哪個框架
- Claude 記得你不喜歡加分號
- Claude 自動套用你的 code style
- 你說一次「記住這個」，下次自動帶入

---

## 快速開始

```bash
# 建立專案 CLAUDE.md
echo "使用 React + TypeScript，縮排用 2 空格" > CLAUDE.md

# 建立個人私用設定（不 commit）
echo "測試環境 URL: http://localhost:3000" > CLAUDE.local.md

# 建立路徑特定規則
mkdir -p .claude/rules
echo "# API 規則" > .claude/rules/api.md
```
