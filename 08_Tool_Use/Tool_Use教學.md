# Tool Use 完整教學

Tool Use（Function Calling）讓 Claude 能在回應中「呼叫工具」，
你的程式執行後把結果回傳，Claude 再用這個結果繼續回答。

---

## 核心流程

```
1. 你定義工具（JSON Schema）
2. 你把問題 + 工具定義一起送給 Claude
3. Claude 決定要不要呼叫工具，以及帶什麼參數
4. 你執行工具，把結果回傳給 Claude
5. Claude 根據結果生成最終回答
```

```python
# 流程示意
response = client.messages.create(
    model="claude-sonnet-4-6",
    tools=[tool_definition],          # 步驟 1：告訴 Claude 有哪些工具
    messages=[{"role": "user", "content": "問題"}]
)

if response.stop_reason == "tool_use":    # 步驟 3：Claude 想呼叫工具
    tool_result = execute_tool(...)       # 步驟 4：你執行工具
    # 步驟 5：把結果送回去
```

---

## 一、定義工具

工具定義就是 JSON Schema，告訴 Claude：這個工具做什麼、需要什麼參數。

```python
tools = [
    {
        "name": "get_weather",
        "description": "取得指定城市的目前天氣。當使用者詢問天氣資訊時呼叫。",
        "input_schema": {
            "type": "object",
            "properties": {
                "city": {
                    "type": "string",
                    "description": "城市名稱，例如 '台北' 或 'Tokyo'"
                },
                "unit": {
                    "type": "string",
                    "enum": ["celsius", "fahrenheit"],
                    "description": "溫度單位，預設 celsius"
                }
            },
            "required": ["city"]
        }
    }
]
```

**description 很重要**：Claude 靠這個判斷什麼時候該用這個工具。
寫越清楚，Claude 呼叫時機越準確。

---

## 二、處理工具呼叫（單輪）

```python
import anthropic
import json

client = anthropic.Anthropic()

def get_weather(city: str, unit: str = "celsius") -> dict:
    """模擬天氣 API"""
    return {"city": city, "temperature": 25, "unit": unit, "condition": "晴天"}

tools = [
    {
        "name": "get_weather",
        "description": "取得指定城市的目前天氣",
        "input_schema": {
            "type": "object",
            "properties": {
                "city": {"type": "string", "description": "城市名稱"},
                "unit": {"type": "string", "enum": ["celsius", "fahrenheit"]}
            },
            "required": ["city"]
        }
    }
]

# 第一輪：送問題給 Claude
response = client.messages.create(
    model="claude-sonnet-4-6",
    max_tokens=1024,
    tools=tools,
    messages=[{"role": "user", "content": "台北現在天氣如何？"}]
)

print(f"stop_reason: {response.stop_reason}")   # "tool_use"

# 處理工具呼叫
tool_results = []
for block in response.content:
    if block.type == "tool_use":
        print(f"Claude 想呼叫：{block.name}，參數：{block.input}")
        
        # 執行工具
        if block.name == "get_weather":
            result = get_weather(**block.input)
        
        tool_results.append({
            "type": "tool_result",
            "tool_use_id": block.id,
            "content": json.dumps(result, ensure_ascii=False)
        })

# 第二輪：把工具結果送回去
final_response = client.messages.create(
    model="claude-sonnet-4-6",
    max_tokens=1024,
    tools=tools,
    messages=[
        {"role": "user", "content": "台北現在天氣如何？"},
        {"role": "assistant", "content": response.content},  # Claude 的工具呼叫
        {"role": "user", "content": tool_results}            # 工具結果
    ]
)

print(final_response.content[0].text)
```

---

## 三、多工具循環（Agentic Loop）

Claude 可能需要連續呼叫多個工具才能回答問題。
用 `while` 迴圈持續處理，直到 `stop_reason == "end_turn"`：

```python
TOOL_MAP = {
    "get_weather": get_weather,
    "calculate": calculate,
    "search_db": search_db,
}

messages = [{"role": "user", "content": user_question}]

while True:
    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=4096,
        tools=tools,
        messages=messages
    )
    
    # 加入 Claude 的回應到對話歷史
    messages.append({"role": "assistant", "content": response.content})
    
    if response.stop_reason == "end_turn":
        # Claude 回答完畢
        print(response.content[-1].text)
        break
    
    if response.stop_reason == "tool_use":
        # 執行所有工具（可能有多個並行呼叫）
        tool_results = []
        for block in response.content:
            if block.type == "tool_use":
                func = TOOL_MAP.get(block.name)
                result = func(**block.input) if func else {"error": "工具不存在"}
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": json.dumps(result, ensure_ascii=False)
                })
        
        messages.append({"role": "user", "content": tool_results})
```

---

## 四、tool_choice 控制

控制 Claude 是否必須使用工具：

```python
# 自動決定（預設）：Claude 自行決定要不要用工具
tool_choice = {"type": "auto"}

# 強制使用至少一個工具
tool_choice = {"type": "any"}

# 強制使用特定工具
tool_choice = {"type": "tool", "name": "get_weather"}

# 完全不用工具（即使定義了工具也不呼叫）
tool_choice = {"type": "none"}

response = client.messages.create(
    model="claude-sonnet-4-6",
    tools=tools,
    tool_choice=tool_choice,
    messages=[...]
)
```

> **`"none"` 的使用時機**：你想讓 Claude 看到工具定義、但這次請求先不執行（例如先讓 Claude 解釋計畫再行動）。

---

## 五、Strict 模式（嚴格 Schema 驗證）

加上 `strict: true` 讓 Claude 嚴格遵守你的 input_schema：

```python
{
    "name": "create_user",
    "description": "建立新使用者",
    "input_schema": {
        "type": "object",
        "properties": {
            "name": {"type": "string"},
            "email": {"type": "string", "format": "email"}
        },
        "required": ["name", "email"],
        "additionalProperties": False    # 不允許額外欄位
    },
    "strict": True   # 強制 schema 驗證
}
```

---

## 六、Tool Use vs MCP 對比

| | Tool Use（直接） | MCP Server |
|-|----------------|------------|
| **工具在哪** | 你的 Python 程式裡 | 獨立的 server 行程 |
| **適合場景** | 單一腳本、自訂 agent | Claude Code、跨專案共用 |
| **複雜度** | 低 | 中（需要 server 架構） |
| **底層** | 就是 Tool Use | 把 Tool Use 包成 JSON-RPC |

---

## 動手練習

建立一個有三個工具的助理：
1. `add(a, b)` — 加法
2. `multiply(a, b)` — 乘法  
3. `get_current_time()` — 取得現在時間

問 Claude：「現在幾點？5 乘以 12 再加 7 等於多少？」
觀察 Claude 是否正確呼叫多個工具並組合結果。
