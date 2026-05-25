# Agent Loop 完整教學

Agent Loop 是所有 AI 代理人的核心架構：
Claude 持續思考、呼叫工具、處理結果，直到完成任務。

---

## 一、ReAct 模式（Reason + Act）

最常見的 Agent 架構：
```
思考（Reason）→ 行動（Act）→ 觀察（Observe）→ 思考 → ...
```

```
Claude 說：「我需要先知道目前的天氣，再決定要不要帶傘。」  ← 思考
Claude 呼叫：get_weather("台北")                             ← 行動
你的程式：執行，回傳 {"temp": 28, "rain": false}             ← 觀察
Claude 說：「28 度不會下雨，不需要帶傘。」                   ← 思考 + 結論
```

---

## 二、基本 Agent Loop 結構

```python
import anthropic
import json

client = anthropic.Anthropic()

def run_agent(task: str, tools: list, tool_map: dict,
              system: str = "", max_steps: int = 10) -> str:
    messages = [{"role": "user", "content": task}]
    
    for step in range(max_steps):
        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=4096,
            system=system,
            tools=tools,
            messages=messages
        )
        
        # 把 Claude 的回應加入對話歷史
        messages.append({"role": "assistant", "content": response.content})
        
        # 任務完成
        if response.stop_reason == "end_turn":
            for block in response.content:
                if hasattr(block, "text"):
                    return block.text
            return "（完成，無文字輸出）"
        
        # 執行工具
        if response.stop_reason == "tool_use":
            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    func = tool_map.get(block.name)
                    try:
                        result = func(**block.input) if func else {"error": f"工具 {block.name} 不存在"}
                    except Exception as e:
                        result = {"error": str(e)}
                    
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": json.dumps(result, ensure_ascii=False)
                    })
            
            messages.append({"role": "user", "content": tool_results})
    
    return f"達到最大步驟數（{max_steps}），任務未完成"
```

---

## 三、加入狀態管理

長任務需要儲存中間狀態，方便中斷後繼續：

```python
import json
from pathlib import Path
from dataclasses import dataclass, asdict
from typing import Any

def serialize_content(content) -> list:
    """把 response.content（Python 物件）轉成可 JSON 序列化的格式"""
    result = []
    for block in content:
        if hasattr(block, "model_dump"):
            result.append(block.model_dump())   # Pydantic v2 SDK
        elif hasattr(block, "dict"):
            result.append(block.dict())         # Pydantic v1 SDK
        else:
            result.append(block)
    return result

@dataclass
class AgentState:
    task: str
    messages: list
    step: int = 0
    completed: bool = False
    result: str = ""

    def save(self, path: str):
        # messages 裡的 assistant content 是 Python 物件，需先序列化
        serializable = []
        for msg in self.messages:
            if msg["role"] == "assistant" and not isinstance(msg["content"], list):
                serializable.append({"role": "assistant", "content": serialize_content(msg["content"])})
            else:
                serializable.append(msg)
        with open(path, "w", encoding="utf-8") as f:
            json.dump({**asdict(self), "messages": serializable}, f, ensure_ascii=False, indent=2)

    @classmethod
    def load(cls, path: str) -> "AgentState":
        with open(path, encoding="utf-8") as f:
            return cls(**json.load(f))


def run_agent_with_checkpoint(task: str, checkpoint_path: str = "agent_state.json"):
    # 嘗試從 checkpoint 繼續
    if Path(checkpoint_path).exists():
        state = AgentState.load(checkpoint_path)
        print(f"從步驟 {state.step} 繼續...")
    else:
        state = AgentState(task=task, messages=[{"role": "user", "content": task}])
    
    while state.step < 20 and not state.completed:
        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=4096,
            tools=tools,
            messages=state.messages
        )
        
        state.messages.append({"role": "assistant", "content": response.content})
        state.step += 1
        state.save(checkpoint_path)   # 每步儲存
        
        if response.stop_reason == "end_turn":
            state.completed = True
            # ... 取得結果
        else:
            # ... 執行工具
            pass
    
    return state.result
```

---

## 四、安全限制設計

Agent 有自主性，需要明確的邊界：

```python
SYSTEM_PROMPT = """
你是一個研究助理，幫使用者收集和整理資訊。

## 你可以做的
- 搜尋公開資訊
- 整理和摘要找到的資料
- 用程式碼分析數據

## 你不可以做的
- 修改任何檔案（除非使用者明確要求）
- 傳送資料到外部服務
- 執行會影響系統的指令
- 繼續超過 10 個步驟

如果任務需要超出以上限制，請停下來詢問使用者。
"""

MAX_STEPS = 10       # 防止無限迴圈
MAX_TOKENS = 50000   # 防止過高費用（估算用）
```

---

## 五、各技術整合對照

| 章節 | 在 Agent 裡的角色 |
|------|-----------------|
| 08 Tool Use | Agent 的「手腳」，執行具體動作 |
| 09 Vision | Agent 的「眼睛」，理解圖片 |
| 10 Batch API | 批次任務時，並行處理多個子問題 |
| 11 Files API | Agent 的「記憶體」，存取文件 |
| 12 Server 工具 | 搜尋、計算能力 |
| 06 Extended Thinking | Agent 的「深度思考」模式 |

---

## 動手練習

修改 `demo_research_agent.py`，加入以下功能：
1. 用 checkpoint 儲存進度（中途 Ctrl+C 後能繼續）
2. 在 system prompt 加入安全限制（不能刪檔、不能發 email）
3. 限制最多 5 個工具呼叫步驟
