# 如何從零寫一個 MCP Server

這份教學帶你一步一步從空白檔案寫出一個完整的 MCP server。
讀完後你會理解每一行程式碼的作用，而不只是複製貼上。

---

## 第 0 步：先搞懂你要做什麼

MCP server 本質是一個**等待命令的程式**：
1. 被 Claude（或你的 client）啟動
2. 告訴 Claude「我有哪些工具」
3. Claude 需要時呼叫工具
4. 你的程式執行，把結果回傳給 Claude

```
Claude ──[你有什麼工具?]──▶ 你的 server
Claude ◀──[工具列表]──────── 你的 server
Claude ──[呼叫 calculate]──▶ 你的 server
Claude ◀──[結果: 42]──────── 你的 server
```

---

## 第 1 步：安裝 MCP SDK

```bash
pip install mcp
```

MCP 的 Python SDK 提供了所有建構 server 需要的類別。

---

## 第 2 步：最小可用的 MCP Server（30 行）

建立 `my_server.py`：

```python
# -*- coding: utf-8 -*-
import sys
import asyncio
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp import types

# 1. 建立 server 實例，給它一個名字
app = Server("my-first-server")

# 2. 宣告工具（Claude 靠這個知道你有什麼能力）
@app.list_tools()
async def list_tools() -> list[types.Tool]:
    return [
        types.Tool(
            name="say_hello",
            description="回傳一句問候語。當使用者打招呼時使用。",
            inputSchema={
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "要問候的名字"}
                },
                "required": ["name"],
            },
        )
    ]

# 3. 實作工具（Claude 呼叫時這裡跑）
@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    if name == "say_hello":
        return [types.TextContent(type="text", text=f"你好，{arguments['name']}！")]

# 4. 啟動（固定寫法）
async def main():
    async with stdio_server() as (read, write):
        await app.run(read, write, app.create_initialization_options())

if __name__ == "__main__":
    asyncio.run(main())
```

**就這樣！** 這已經是一個完整、可用的 MCP server。

---

## 第 3 步：理解每個部分

### `Server("name")` — 建立 server

```python
app = Server("my-first-server")
```
名字是這個工具集的 ID，在 Claude Desktop 的 MCP 設定中會看到。

---

### `@app.list_tools()` — 宣告工具

```python
@app.list_tools()
async def list_tools() -> list[types.Tool]:
    return [types.Tool(...)]
```

這個函數只跑一次：當 Claude 連線後問「你有哪些工具？」時。
回傳的是 `Tool` 物件的清單，每個工具要有：

| 欄位 | 必填 | 說明 |
|------|------|------|
| `name` | ✅ | 工具的唯一識別名稱（英文、底線） |
| `description` | ✅ | **最重要**！Claude 靠這個決定要不要呼叫 |
| `inputSchema` | ✅ | JSON Schema，定義參數格式 |

---

### `inputSchema` — 參數定義

這是 JSON Schema 格式，告訴 Claude 這個工具需要什麼參數：

```python
inputSchema={
    "type": "object",
    "properties": {
        "city": {
            "type": "string",
            "description": "城市名稱，例如台北、高雄"
        },
        "unit": {
            "type": "string",
            "enum": ["celsius", "fahrenheit"],  # 限定只能填這兩個值
            "default": "celsius"
        },
        "days": {
            "type": "integer",
            "description": "預報天數，1-7",
            "minimum": 1,
            "maximum": 7
        }
    },
    "required": ["city"]  # 只有 city 是必填，其他有預設值
}
```

常用 JSON Schema 類型：
- `"type": "string"` — 字串
- `"type": "integer"` — 整數
- `"type": "number"` — 數字（含小數）
- `"type": "boolean"` — true/false
- `"type": "array"` — 陣列
- `"enum": [...]` — 限定可選值

---

### `@app.call_tool()` — 工具執行

```python
@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    if name == "tool_a":
        # 做事情...
        return [types.TextContent(type="text", text="結果")]
    elif name == "tool_b":
        ...
```

注意：
- `name` 是工具名稱（對應 `list_tools` 裡的 `name`）
- `arguments` 是 dict，鍵對應 `inputSchema` 的 `properties`
- 一定要回傳 `list[types.TextContent]`（一個 list）
- 加上 `else` 或 `raise` 處理未知工具名

---

### 回傳格式

最常用的是文字：
```python
return [types.TextContent(type="text", text="你的結果")]
```

如果要回傳多段：
```python
return [
    types.TextContent(type="text", text="第一段"),
    types.TextContent(type="text", text="第二段"),
]
```

---

## 第 4 步：寫出好的 description

**description 是 MCP 最重要的部分。** Claude 完全靠它決定何時、是否呼叫工具。

### 爛的 description（Claude 不知道什麼時候用）

```python
description="查詢天氣"
```

### 好的 description

```python
description=(
    "查詢指定城市的即時天氣和未來預報。"
    "當使用者問天氣、氣溫、會不會下雨、要帶傘嗎等問題時使用。"
    "支援台灣所有縣市和全球主要城市。"
)
```

**好的 description 要包含：**
1. 工具做什麼（一句話）
2. **什麼情況下 Claude 應該呼叫它**（關鍵！）
3. 支援什麼範圍或格式

---

## 第 5 步：加入錯誤處理

```python
@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    try:
        if name == "fetch_data":
            result = do_something(arguments["query"])
            return [types.TextContent(type="text", text=result)]
        else:
            return [types.TextContent(type="text", text=f"未知工具：{name}")]
    except KeyError as e:
        # 缺少必要參數
        return [types.TextContent(type="text", text=f"缺少參數：{e}")]
    except Exception as e:
        # 其他錯誤
        return [types.TextContent(type="text", text=f"執行失敗：{type(e).__name__}: {e}")]
```

MCP 的慣例是：**不要讓 server crash**，把錯誤包成文字回傳給 Claude，
讓 Claude 決定如何處理（通常它會告訴使用者發生了什麼）。

---

## 第 6 步：設定 Claude Code 使用你的 server

在專案目錄建立 `.claude/settings.local.json`：

```json
{
  "mcpServers": {
    "my-server": {
      "command": "python",
      "args": ["絕對路徑/my_server.py"]
    }
  }
}
```

然後執行 `claude`，Claude 就會自動啟動你的 server。

---

## 完整範例：一個實用的待辦事項 MCP

```python
# -*- coding: utf-8 -*-
"""待辦事項 MCP Server — 示範有狀態的工具"""

import sys
import asyncio
import json
from pathlib import Path
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp import types

app = Server("todo-server")
TODO_FILE = Path(__file__).parent / "todos.json"


def load_todos() -> list[dict]:
    if TODO_FILE.exists():
        return json.loads(TODO_FILE.read_text(encoding="utf-8"))
    return []


def save_todos(todos: list[dict]):
    TODO_FILE.write_text(json.dumps(todos, ensure_ascii=False, indent=2), encoding="utf-8")


@app.list_tools()
async def list_tools() -> list[types.Tool]:
    return [
        types.Tool(
            name="list_todos",
            description=(
                "列出所有待辦事項。當使用者問「我有哪些待辦事項」、"
                "「今天要做什麼」、「todo 清單」時使用。"
            ),
            inputSchema={"type": "object", "properties": {}, "required": []},
        ),
        types.Tool(
            name="add_todo",
            description=(
                "新增一個待辦事項。當使用者說「幫我記住要做 X」、"
                "「加入待辦：X」時使用。"
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "task": {"type": "string", "description": "待辦事項內容"}
                },
                "required": ["task"],
            },
        ),
        types.Tool(
            name="complete_todo",
            description="標記待辦事項為完成。當使用者說完成了某件事時使用。",
            inputSchema={
                "type": "object",
                "properties": {
                    "index": {"type": "integer", "description": "待辦事項編號（從 1 開始）"}
                },
                "required": ["index"],
            },
        ),
    ]


@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    todos = load_todos()

    if name == "list_todos":
        if not todos:
            return [types.TextContent(type="text", text="沒有待辦事項")]
        lines = [f"{i+1}. {'✅' if t['done'] else '⬜'} {t['task']}" for i, t in enumerate(todos)]
        return [types.TextContent(type="text", text="\n".join(lines))]

    elif name == "add_todo":
        todos.append({"task": arguments["task"], "done": False})
        save_todos(todos)
        return [types.TextContent(type="text", text=f"已新增：{arguments['task']}")]

    elif name == "complete_todo":
        idx = arguments["index"] - 1
        if 0 <= idx < len(todos):
            todos[idx]["done"] = True
            save_todos(todos)
            return [types.TextContent(type="text", text=f"已完成：{todos[idx]['task']}")]
        return [types.TextContent(type="text", text=f"找不到編號 {arguments['index']}")]


async def main():
    async with stdio_server() as (read, write):
        await app.run(read, write, app.create_initialization_options())

if __name__ == "__main__":
    asyncio.run(main())
```

---

## 常見問題

**Q：server.py 直接執行沒有輸出？**  
A：正常的。MCP server 等待 client 連線，直接執行會卡住，要用 test_client.py 測試。

**Q：Claude 不呼叫我的工具？**  
A：description 寫得不夠清楚。加上「當使用者說 X 時使用」這種明確觸發條件。

**Q：工具呼叫後 Claude 說「工具回傳了結果但我不確定...」？**  
A：回傳的文字格式不夠清楚，加上更多結構（換行、標籤、欄位名稱）。

**Q：如何傳遞複雜的資料結構？**  
A：回傳 JSON 字串，Claude 能理解 JSON。
```python
import json
return [types.TextContent(type="text", text=json.dumps(data, ensure_ascii=False))]
```

---

## 下一步

1. 改造這份範例，加入你自己的工具
2. 看 `hello_mcp/server.py` 理解三個工具的實作
3. 看 `../02_Jira_MCP/server.py` 理解企業級 MCP 的架構
