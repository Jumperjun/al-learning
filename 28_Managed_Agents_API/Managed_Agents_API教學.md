# Anthropic Managed Agents API 完整教學

Managed Agents API 是 Anthropic 在 2026 年推出的原生 Agent 平台。
你不用自己實作 Agent Loop、工具管理、狀態持久化——Anthropic 幫你管。

---

## 和自己實作 Agent 的差異

| | 自己實作 Agent Loop | Managed Agents API |
|-|--------------------|--------------------|
| **工具管理** | 自己寫、自己執行 | 宣告即可，平台執行 |
| **狀態持久化** | 自己存 JSON / DB | 內建（跨 session）|
| **容器環境** | 自己管理 | 內建雲端容器 |
| **平行化** | 手動 threading | 自動 |
| **監控** | 自己加 logging | 內建 Dashboard |
| **適合場景** | 客製化需求 | 快速上線、標準場景 |

---

## 核心概念

| 概念 | 說明 |
|------|------|
| **Agent** | 模型、system prompt、工具設定的組合（可重複使用）|
| **Environment** | Agent 執行的容器設定（雲端或自架）|
| **Session** | 一次 Agent 的執行實例（有狀態、可持續）|
| **Events** | 你的程式和 Agent 之間的訊息（user message、tool result、status）|

> **Beta 注意**：所有端點需要 `managed-agents-2026-04-01` beta header，
> Python SDK 會自動附上，不需要手動設定。

---

## 一、建立 Agent

```python
from anthropic import Anthropic

client = Anthropic()

# 步驟 1：建立 Agent（定義角色和工具）
agent = client.beta.agents.create(
    name="coding-assistant",
    model="claude-opus-4-7",
    system="你是資深 Java Spring Boot 開發助理，協助寫 clean、有文件的程式碼。",
    tools=[
        {"type": "agent_toolset_20260401"},   # ← 內建工具集（bash、file、web_search 等）
    ]
)
print(f"Agent ID: {agent.id}, version: {agent.version}")
```

---

## 二、建立 Environment（執行環境）

```python
# 步驟 2：建立執行環境（容器）
environment = client.beta.environments.create(
    name="my-dev-env",
    config={
        "type": "cloud",
        "networking": {"type": "unrestricted"}  # 允許網路存取
    }
)
print(f"Environment ID: {environment.id}")
```

---

## 三、建立 Session 並 Streaming 互動

```python
# 步驟 3：建立 Session
session = client.beta.sessions.create(
    agent=agent.id,
    environment_id=environment.id,
    title="Spring Boot 程式碼生成任務"
)
print(f"Session ID: {session.id}")

# 步驟 4：開啟 stream，送出訊息，接收事件
with client.beta.sessions.events.stream(session.id) as stream:
    # 送出 user message
    client.beta.sessions.events.send(
        session.id,
        events=[
            {
                "type": "user.message",
                "content": [
                    {
                        "type": "text",
                        "text": "幫我建立一個 Spring Boot REST Controller，實作用戶的 CRUD 操作"
                    }
                ]
            }
        ]
    )

    # 接收 streaming 事件
    for event in stream:
        match event.type:
            case "agent.message":
                for block in event.content:
                    print(block.text, end="", flush=True)
            case "agent.tool_use":
                print(f"\n[使用工具：{event.name}]")
            case "session.status_idle":
                print("\n\n✅ Agent 完成")
                break
```

---

## 四、典型輸出流程

```
我會建立一個 Spring Boot REST Controller。
[使用工具：write]
[使用工具：bash]
程式碼已生成並測試通過。

✅ Agent 完成
```

---

## 五、完整範例（一次跑完）

```python
from anthropic import Anthropic

client = Anthropic()

def run_agent_task(task: str) -> None:
    """建立 Agent、Environment、Session，執行一個任務"""

    # 建立 Agent（生產環境建議重用 agent_id，不要每次重建）
    agent = client.beta.agents.create(
        name="dev-assistant",
        model="claude-opus-4-7",
        system="你是 Java Spring Boot + React 全棧開發助理。",
        tools=[{"type": "agent_toolset_20260401"}]
    )

    # 建立環境
    env = client.beta.environments.create(
        name="task-env",
        config={"type": "cloud", "networking": {"type": "unrestricted"}}
    )

    # 建立 Session
    session = client.beta.sessions.create(
        agent=agent.id,
        environment_id=env.id,
        title=task[:50]
    )

    # 串流執行
    with client.beta.sessions.events.stream(session.id) as stream:
        client.beta.sessions.events.send(
            session.id,
            events=[{
                "type": "user.message",
                "content": [{"type": "text", "text": task}]
            }]
        )

        for event in stream:
            match event.type:
                case "agent.message":
                    for block in event.content:
                        print(block.text, end="", flush=True)
                case "agent.tool_use":
                    print(f"\n[工具：{event.name}]")
                case "session.status_idle":
                    print("\n✅ 完成")
                    break

# 使用
run_agent_task("幫我分析這個 Java 專案的結構，生成 README.md")
```

---

## 六、什麼時候用 Managed Agents vs 自己實作？

```
你的需求：

├── 需要容器環境（跑 bash、寫檔案）→ Managed Agents
│
├── 標準的 Agent 行為，快速上線 → Managed Agents
│
├── 需要深度自訂流程邏輯 → 自己實作（或 LangGraph）
│
├── 成本極度敏感 → 自己實作（可以更精細控制）
│
└── 企業合規需求（資料不出境）→ 自己實作 + 私有部署
```

---

## 七、目前限制（2026 年 5 月）

- **Beta 功能**：API 可能有變動
- **費用**：Managed Agents 有額外的平台費用
- **自架 sandbox**：Self-hosted sandboxes 在 public beta 階段

---

## 動手練習

1. 建立一個 Managed Agent，讓它能生成並執行 Python 程式
2. 試試看讓 Agent 寫一個檔案、再讀回來驗證
3. 比較 Managed Agent vs 自己實作 Agent Loop 的程式碼複雜度
