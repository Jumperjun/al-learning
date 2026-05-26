# LangGraph 完整教學

LangGraph 是 2026 年最流行的 AI Agent 框架。
用「圖（Graph）」定義 Agent 的工作流程——節點是步驟，邊是條件判斷。

比自己寫 while loop 好在：可視化、可以 retry、支援人工介入、狀態持久化。

---

## 為什麼選 LangGraph？

| | 自己寫 while loop | LangGraph |
|-|-----------------|-----------|
| 複雜條件分支 | 程式碼亂 | 圖結構清晰 |
| 中途人工確認 | 難實作 | `interrupt()` 一行搞定 |
| 狀態持久化 | 自己實作 | 內建 checkpointing |
| Debug | print 大法 | 圖形化追蹤 |
| 平行執行多個步驟 | 手動 threading | 自動平行化 |

---

## 安裝

```bash
pip install langgraph langchain-anthropic
```

---

## 一、最簡單的 LangGraph（3 個節點）

```python
# -*- coding: utf-8 -*-
import sys
sys.stdout.reconfigure(encoding="utf-8")

from typing import TypedDict, Annotated
from langgraph.graph import StateGraph, START, END   # START 是新版推薦寫法
from langchain_anthropic import ChatAnthropic
import operator

# 1. 定義 State（貫穿整個 graph 的共享資料）
class ReviewState(TypedDict):
    code: str
    summary: str
    issues: list[str]
    review_comment: str

# 2. 初始化模型
llm = ChatAnthropic(model="claude-sonnet-4-6")

# 3. 定義節點（每個節點是一個函數）
def summarize_node(state: ReviewState) -> ReviewState:
    """節點 1：摘要程式碼"""
    response = llm.invoke(f"用 3 句話摘要這段程式碼做什麼：\n{state['code']}")
    return {"summary": response.content}

def find_issues_node(state: ReviewState) -> ReviewState:
    """節點 2：找問題"""
    response = llm.invoke(
        f"程式碼摘要：{state['summary']}\n\n找出 bug、安全問題、效能問題，用條列式："
    )
    issues = [line.strip() for line in response.content.split("\n") if line.strip()]
    return {"issues": issues}

def write_review_node(state: ReviewState) -> ReviewState:
    """節點 3：寫 review 評語"""
    issues_text = "\n".join(state["issues"])
    response = llm.invoke(
        f"問題清單：\n{issues_text}\n\n寫一份友善的 code review 評語（繁體中文）："
    )
    return {"review_comment": response.content}

# 4. 建立 Graph
builder = StateGraph(ReviewState)
builder.add_node("summarize", summarize_node)
builder.add_node("find_issues", find_issues_node)
builder.add_node("write_review", write_review_node)

# 5. 定義邊（執行順序）
# ⚠️ 注意：set_entry_point() 已廢棄，改用 add_edge(START, ...)
builder.add_edge(START, "summarize")
builder.add_edge("summarize", "find_issues")
builder.add_edge("find_issues", "write_review")
builder.add_edge("write_review", END)

graph = builder.compile()

# 6. 執行
result = graph.invoke({"code": "def get_user(id): return db.execute(f'SELECT * FROM users WHERE id={id}')"})
print(result["review_comment"])
```

---

## 二、條件分支（Conditional Edges）

根據狀態決定走哪條路：

```python
def should_escalate(state: ReviewState) -> str:
    """路由函數：決定下一個節點"""
    critical_issues = [i for i in state["issues"] if "SQL injection" in i or "security" in i.lower()]

    if critical_issues:
        return "escalate"   # 有安全問題 → 升級處理
    elif len(state["issues"]) > 5:
        return "deep_review"  # 問題很多 → 深度審查
    else:
        return "write_review"  # 正常 → 寫評語

def escalate_node(state: ReviewState) -> ReviewState:
    """升級節點：通知資安團隊"""
    return {"review_comment": "🚨 發現安全問題，已通知資安團隊，PR 暫時封鎖。"}

builder.add_node("escalate", escalate_node)

# 條件邊
builder.add_conditional_edges(
    "find_issues",
    should_escalate,
    {
        "escalate": "escalate",
        "deep_review": "deep_review",
        "write_review": "write_review"
    }
)
builder.add_edge("escalate", END)
```

---

## 三、人工介入（Human-in-the-loop）

讓 Agent 在關鍵步驟等待人工確認：

```python
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import interrupt

def dangerous_action_node(state: ReviewState) -> ReviewState:
    """需要人工確認的步驟"""

    # interrupt() 讓 graph 暫停，等待人工回覆
    human_response = interrupt({
        "message": f"以下 PR 包含安全風險，是否自動拒絕？",
        "issues": state["issues"],
        "action": "auto_reject"
    })

    if human_response == "yes":
        return {"review_comment": "PR 已自動拒絕，請聯繫資安團隊。"}
    else:
        return {"review_comment": "人工確認通過，繼續處理。"}

# 必須加 checkpointer 才能支援 interrupt
checkpointer = InMemorySaver()
graph = builder.compile(checkpointer=checkpointer)

# 執行到 interrupt 點
config = {"configurable": {"thread_id": "pr-review-001"}}
result = graph.invoke({"code": risky_code}, config)
# → graph 暫停

# 人工確認後繼續
result = graph.invoke(Command(resume="yes"), config)
```

---

## 四、平行執行（Send API）

同時分析多個檔案，最後彙整：

```python
from langgraph.types import Send

class BatchReviewState(TypedDict):
    files: list[str]
    individual_reviews: Annotated[list, operator.add]  # 累加，支援平行
    final_summary: str

def route_to_workers(state: BatchReviewState) -> list[Send]:
    """把每個檔案分配給 worker 平行處理"""
    return [
        Send("review_single_file", {"code": file_content, "filename": fname})
        for fname, file_content in zip(state["filenames"], state["files"])
    ]

def review_single_file(state: dict) -> dict:
    """單個檔案的 review（平行執行）"""
    response = llm.invoke(f"Review {state['filename']}:\n{state['code']}")
    return {"individual_reviews": [{"file": state["filename"], "review": response.content}]}

builder.add_conditional_edges("start", route_to_workers, ["review_single_file"])
```

---

## 五、狀態持久化（Checkpointing）

中途停了也能繼續：

```python
from langgraph.checkpoint.sqlite import SqliteSaver

# 儲存到 SQLite
with SqliteSaver.from_conn_string("checkpoints.db") as checkpointer:
    graph = builder.compile(checkpointer=checkpointer)

    # 第一次跑（假設中途失敗）
    config = {"configurable": {"thread_id": "task-123"}}
    result = graph.invoke(initial_state, config)

    # 恢復（從上次停的地方繼續）
    state = graph.get_state(config)
    print(f"目前節點：{state.next}")
    graph.invoke(None, config)  # 繼續
```

---

## 六、LangGraph vs 其他框架

| 框架 | 適合 | 不適合 |
|------|------|--------|
| **LangGraph** | 複雜流程、需要分支 / retry / 人工介入 | 快速原型 |
| **CrewAI** | 多個 AI 角色分工 | 精細控制 |
| **AutoGen** | 多輪對話、動態角色 | 簡單流程 |
| **直接用 Claude API** | 簡單直線任務 | 複雜 Agent |

---

## 動手練習

1. 建立一個 3 節點的 PR 審查 Graph（摘要 → 找問題 → 寫評語）
2. 加入條件分支：發現 SQL injection 就走「升級」路徑
3. 加入 human-in-the-loop：要自動更新 Jira 時先問人
