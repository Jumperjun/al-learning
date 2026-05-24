# 08 Tool Use / Function Calling

讓 Claude 能夠呼叫你定義的工具——這是 MCP 的底層基礎，也是 AI Agent 的核心機制。

---

## 這個資料夾的範圍

「**在 Python 裡直接定義工具，讓 Claude 決定何時呼叫**」

> Tool Use 是 MCP 的基礎概念。先懂 Tool Use，才真正懂 MCP 在幹嘛。

| 檔案 | 內容 |
|------|------|
| `Tool_Use教學.md` | 完整教學：定義工具、處理呼叫、多工具循環 |
| `demo_tool_use.py` | 可執行示範：計算機、天氣查詢、資料庫查找 |

---

## 快速開始

```bash
python demo_tool_use.py
python demo_tool_use.py --demo calculator
python demo_tool_use.py --demo weather
python demo_tool_use.py --demo multi
```

---

## Tool Use vs MCP 的關係

```
你寫的工具定義（JSON Schema）
        ↓
   Tool Use API        ← 你直接在 Python 裡處理工具呼叫
        ↓
      MCP Server       ← 把工具包成獨立 server，讓 Claude Code 載入
```

MCP 只是把 Tool Use 包裝成一個可重複使用的服務，核心邏輯是一樣的。
