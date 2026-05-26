# Multi-Agent 協作完整教學

多個 AI 代理人分工合作，每個代理人只做自己最擅長的部分。
比單一 Agent 更適合複雜、多步驟的任務。

---

## 核心概念

```
使用者任務
    ↓
[Orchestrator]（統籌者）
    ├──▶ [Researcher Agent]  搜尋和整理資料
    ├──▶ [Coder Agent]       撰寫程式碼
    └──▶ [Reviewer Agent]    審查和驗證
              ↓
         彙整結果
```

每個 Agent 有自己的：
- 角色定義（系統 prompt）
- 工具集（只拿自己需要的工具）
- 模型選擇（複雜任務用 Opus，簡單的用 Haiku）

---

## 一、用 Claude 原生 API 實作 Multi-Agent

不依賴框架，直接用多個 Claude API 呼叫：

```python
# -*- coding: utf-8 -*-
import anthropic
import json

client = anthropic.Anthropic()

class Agent:
    """基本 Agent 類別"""

    def __init__(self, name: str, role: str, model: str, tools: list = None):
        self.name = name
        self.role = role
        self.model = model
        self.tools = tools or []

    def run(self, task: str, context: str = "") -> str:
        """執行一個任務，回傳結果"""
        messages = [{"role": "user", "content": task}]

        if context:
            messages.insert(0, {
                "role": "user",
                "content": f"[前面的 Agent 的工作成果]\n{context}"
            })
            messages.insert(1, {
                "role": "assistant",
                "content": "我了解了前面的進度，我來接手我的部分。"
            })

        response = client.messages.create(
            model=self.model,
            max_tokens=2048,
            system=self.role,
            messages=messages
        )

        result = response.content[0].text
        print(f"[{self.name}] 完成")
        return result


class MultiAgentPipeline:
    """順序執行的 Multi-Agent Pipeline"""

    def __init__(self, agents: list[Agent]):
        self.agents = agents

    def run(self, initial_task: str) -> dict:
        """依序執行每個 Agent，前一個的輸出傳給下一個"""
        context = ""
        results = {}

        for agent in self.agents:
            print(f"\n▶ {agent.name} 開始工作...")
            output = agent.run(initial_task, context)
            results[agent.name] = output
            context = output  # 傳給下一個 Agent

        return results
```

---

## 二、實際範例：PR 全自動審查流程

```python
# 定義三個 Agent，各司其職

summarizer = Agent(
    name="摘要員",
    role="""你是 PR 摘要專家。
你的任務：閱讀 PR diff，用條列式說明「這個 PR 改了什麼」。
只描述事實，不做評價。輸出 5-10 個要點。""",
    model="claude-haiku-4-5-20251001"  # 簡單任務用便宜模型
)

security_reviewer = Agent(
    name="安全審查員",
    role="""你是資安專家，專門找程式碼中的安全漏洞。
關注：SQL injection、XSS、不安全的 API、硬編碼密鑰、權限問題。
對每個問題說明：檔案、行號、風險等級（高/中/低）、修復建議。""",
    model="claude-sonnet-4-6"  # 需要深度思考
)

comment_writer = Agent(
    name="評語撰寫員",
    role="""你是資深工程師，負責撰寫友善的 code review 評語。
根據安全審查員的發現，寫一份：
1. 正面肯定優點
2. 清楚指出問題（帶行號）
3. 給出具體修改建議
用繁體中文，語氣友善但直接。""",
    model="claude-haiku-4-5-20251001"
)

# 執行
pipeline = MultiAgentPipeline([summarizer, security_reviewer, comment_writer])

pr_diff = """
diff --git a/src/UserController.java b/src/UserController.java
+    public User getUser(@PathVariable String userId) {
+        String sql = "SELECT * FROM users WHERE id = " + userId;
+        return jdbcTemplate.queryForObject(sql, User.class);
+    }
"""

results = pipeline.run(f"審查這個 PR：\n{pr_diff}")
print("\n=== 最終 Review 評語 ===")
print(results["評語撰寫員"])
```

---

## 三、Orchestrator 模式（動態分派）

讓一個 Orchestrator Agent 決定要派哪些 Sub-Agent：

```python
class OrchestratorAgent:
    """決定派哪些 Agent 處理任務"""

    def __init__(self, sub_agents: dict[str, Agent]):
        self.sub_agents = sub_agents

    def plan(self, task: str) -> list[str]:
        """讓 Claude 決定執行計畫"""
        agent_list = "\n".join(f"- {name}: {agent.role[:100]}"
                               for name, agent in self.sub_agents.items())

        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=300,
            messages=[{
                "role": "user",
                "content": f"""可用的 Agent：
{agent_list}

任務：{task}

請決定要用哪些 Agent，以及執行順序（JSON array of agent names）："""
            }]
        )

        return json.loads(response.content[0].text)

    def run(self, task: str) -> dict:
        plan = self.plan(task)
        print(f"執行計畫：{' → '.join(plan)}")

        results = {}
        context = ""
        for agent_name in plan:
            agent = self.sub_agents[agent_name]
            output = agent.run(task, context)
            results[agent_name] = output
            context = output

        return results


# 使用
orchestrator = OrchestratorAgent({
    "摘要員": summarizer,
    "安全審查員": security_reviewer,
    "評語撰寫員": comment_writer,
    "Jira建立員": Agent(
        name="Jira建立員",
        role="根據 review 結果，建立對應的 Jira tickets",
        model="claude-haiku-4-5-20251001"
    )
})

results = orchestrator.run("分析並審查這個 PR，有安全問題就建 Jira ticket")
```

---

## 四、CrewAI 框架（快速原型）

```bash
pip install crewai
```

```python
from crewai import Agent, Task, Crew

# 定義 Agent
researcher = Agent(
    role="技術研究員",
    goal="找出最佳的技術解決方案",
    backstory="你有 10 年後端開發經驗，擅長評估技術方案的優缺點",
    llm="claude-sonnet-4-6"
)

coder = Agent(
    role="資深開發者",
    goal="實作技術方案，確保程式碼品質",
    backstory="你是 Java Spring Boot 和 React 全棧工程師",
    llm="claude-sonnet-4-6"
)

# 定義 Task
research_task = Task(
    description="研究如何在 Spring Boot 實作 JWT 認證，列出最佳做法",
    agent=researcher,
    expected_output="JWT 認證方案比較和推薦"
)

code_task = Task(
    description="根據研究結果，實作 JWT 認證的 Spring Boot 程式碼",
    agent=coder,
    context=[research_task],  # 依賴 research_task 的輸出
    expected_output="完整可用的 Java 程式碼"
)

# 執行
crew = Crew(agents=[researcher, coder], tasks=[research_task, code_task])
result = crew.kickoff()
print(result)
```

---

## 五、Multi-Agent 的注意事項

| 問題 | 解法 |
|------|------|
| **費用倍增** | 每個 Agent 都有費用，只用在真正需要的地方 |
| **速度慢** | 順序執行時間加倍；改成平行執行可解 |
| **錯誤傳遞** | A 的錯誤輸出會讓 B 也出錯，要加驗證層 |
| **難以 Debug** | 記錄每個 Agent 的輸入輸出，加 logging |

---

## 動手練習

1. 實作一個 2-Agent pipeline：Agent A 分析需求，Agent B 寫對應的 test cases
2. 用 Orchestrator 模式讓 Claude 自動決定派哪些 Agent
3. 比較 Multi-Agent 和 Single Agent 解決同一個問題的品質和費用差異
