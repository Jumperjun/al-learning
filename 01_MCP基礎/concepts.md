# MCP（Model Context Protocol）深度解說

## MCP 是什麼？

MCP 是 Anthropic 設計的開放協議，讓 AI 模型（如 Claude）能夠安全地存取外部工具和資料來源。

簡單說：**MCP 就是 Claude 的「插件系統」**。

---

## 傳統做法 vs MCP

### 傳統做法（硬編碼工具）
```
使用者 → Claude → [你在 prompt 裡描述工具] → Claude 生成呼叫字串 → 你的程式解析字串 → 執行
```
問題：容易出錯、難以維護、每個應用都要自己實作一套。

### MCP 做法
```
使用者 → Claude → [MCP 協議] → MCP Server → 工具執行 → 結果回傳
```
優點：標準化、可重用、任何支援 MCP 的 AI 都能使用你的 server。

---

## 核心概念

### 1. MCP Server
- 一個獨立的程式（通常是 Python 或 TypeScript）
- 宣告它提供哪些「工具（tools）」
- 等待 AI 呼叫，執行後回傳結果

### 2. MCP Client
- 通常是 AI 應用（Claude Desktop、Claude Code、你自己寫的程式）
- 啟動 MCP server，問它有哪些工具
- 需要時，叫 Claude 選擇並呼叫工具

### 3. 工具（Tool）
每個工具有三個部分：
```python
{
    "name": "get_weather",          # 工具名稱
    "description": "查詢某城市的天氣",  # 讓 Claude 知道什麼時候用這個工具
    "inputSchema": {                # 參數定義（JSON Schema）
        "type": "object",
        "properties": {
            "city": {"type": "string", "description": "城市名稱"}
        },
        "required": ["city"]
    }
}
```

### 4. 傳輸層（Transport）
MCP 支援兩種傳輸方式：
- **stdio**：透過標準輸入/輸出通訊（本地工具，最常用）
- **SSE（Server-Sent Events）**：透過 HTTP（遠端工具）

---

## MCP 訊息流程

```
1. Client 啟動 Server（subprocess）
2. Client 發送 initialize 請求
3. Server 回應自己的能力（capabilities）
4. Client 發送 tools/list 請求
5. Server 回傳工具列表
6. 使用者輸入 → Claude 判斷需要用工具
7. Client 發送 tools/call 請求（帶參數）
8. Server 執行工具，回傳結果
9. Claude 根據結果繼續回答
```

---

## 實際 JSON 訊息長什麼樣

### 工具列表請求
```json
{"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}}
```

### 工具列表回應
```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "tools": [
      {
        "name": "calculate",
        "description": "執行數學計算",
        "inputSchema": {
          "type": "object",
          "properties": {
            "expression": {"type": "string"}
          },
          "required": ["expression"]
        }
      }
    ]
  }
}
```

### 工具呼叫請求
```json
{
  "jsonrpc": "2.0",
  "id": 2,
  "method": "tools/call",
  "params": {
    "name": "calculate",
    "arguments": {"expression": "2 + 2 * 3"}
  }
}
```

### 工具呼叫回應
```json
{
  "jsonrpc": "2.0",
  "id": 2,
  "result": {
    "content": [{"type": "text", "text": "8"}],
    "isError": false
  }
}
```

---

## 為什麼 description 很重要？

Claude 完全靠 `description` 決定要不要呼叫工具。

**爛的 description：**
```python
"description": "處理 Jira"  # Claude 不知道什麼時候用
```

**好的 description：**
```python
"description": "查詢 Jira 中的 issues。當使用者問到任何關於任務、bug、ticket、工作項目時使用。支援 JQL 查詢語法。"
```

---

## 下一步

讀完這份文件後，去跑 `hello_mcp/server.py`：
```bash
cd hello_mcp
python test_client.py
```
你會看到完整的 JSON 訊息流程，讓概念具體化。
