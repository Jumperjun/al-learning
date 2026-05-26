# Structured Output 完整教學

讓 Claude 穩定輸出 JSON，不是自由文字。
AI 回傳的結果能直接被你的 Java / React 程式使用，不需要自己解析。

---

## 為什麼需要 Structured Output？

```
❌ 沒有結構化：「這個 bug 的優先級是高，原因是影響到登入功能...」（要自己剪字串）
✅ 有結構化：{"priority": "high", "reason": "影響登入", "affected_users": 1200}
```

---

## 一、方法 1：在 System Prompt 指定格式（最簡單）

```python
import anthropic
import json

client = anthropic.Anthropic()

response = client.messages.create(
    model="claude-sonnet-4-6",
    max_tokens=1024,
    system="""你是程式碼審查助理。
永遠只輸出 JSON，不要有其他文字。
格式：
{
  "severity": "high|medium|low",
  "issues": [{"line": int, "description": str, "fix": str}],
  "overall_score": int   // 0-100
}""",
    messages=[{"role": "user", "content": f"審查這段程式碼：\n{code}"}]
)

result = json.loads(response.content[0].text)
print(f"嚴重度：{result['severity']}")
for issue in result["issues"]:
    print(f"第 {issue['line']} 行：{issue['description']}")
```

---

## 二、方法 2：Tool Use 強制 JSON Schema（最可靠）

用 tool use 的 `input_schema` 當作 JSON Schema 驗證器，Claude 一定會輸出符合 schema 的 JSON：

```python
def extract_structured(text: str, schema: dict, description: str) -> dict:
    """強制讓 Claude 輸出符合 schema 的 JSON"""
    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1024,
        tools=[{
            "name": "output_result",
            "description": description,
            "input_schema": schema
        }],
        tool_choice={"type": "tool", "name": "output_result"},  # 強制使用這個工具
        messages=[{"role": "user", "content": text}]
    )

    # 工具呼叫的 input 就是我們要的 JSON
    for block in response.content:
        if block.type == "tool_use":
            return block.input

    raise ValueError("沒有工具呼叫")
```

### 範例：分析 Jira ticket

```python
ticket_schema = {
    "type": "object",
    "properties": {
        "priority": {
            "type": "string",
            "enum": ["critical", "high", "medium", "low"]
        },
        "category": {
            "type": "string",
            "enum": ["bug", "feature", "improvement", "question"]
        },
        "affected_components": {
            "type": "array",
            "items": {"type": "string"}
        },
        "estimated_hours": {
            "type": "number",
            "description": "預估工時（小時）"
        },
        "requires_backend": {"type": "boolean"},
        "requires_frontend": {"type": "boolean"},
        "summary": {
            "type": "string",
            "description": "50 字以內的中文摘要"
        }
    },
    "required": ["priority", "category", "summary", "requires_backend", "requires_frontend"]
}

ticket_text = """
BUG: 使用者在 Chrome 上登入後，頁面白屏。
已確認是 JWT token 在某些情況下回傳空字串。
影響所有使用 Chrome 的用戶，約 60%。
"""

result = extract_structured(
    text=ticket_text,
    schema=ticket_schema,
    description="分析 Jira ticket 並填入所有欄位"
)

print(json.dumps(result, ensure_ascii=False, indent=2))
# {
#   "priority": "critical",
#   "category": "bug",
#   "affected_components": ["auth", "frontend"],
#   "estimated_hours": 4,
#   "requires_backend": true,
#   "requires_frontend": true,
#   "summary": "Chrome 登入後白屏，JWT token 回傳空字串"
# }
```

---

## 三、方法 3：搭配 Pydantic（Python 最佳實踐）

用 Pydantic 定義資料模型，自動生成 JSON Schema：

```python
# pip install pydantic
from pydantic import BaseModel, Field
from typing import Literal
import json

class BugReport(BaseModel):
    priority: Literal["critical", "high", "medium", "low"]
    category: Literal["bug", "feature", "improvement"]
    title: str = Field(..., max_length=100, description="簡短標題")
    affected_users_percent: float = Field(..., ge=0, le=100)
    components: list[str]
    requires_db_migration: bool

def parse_with_pydantic(text: str, model_class: type[BaseModel]) -> BaseModel:
    """讓 Claude 輸出符合 Pydantic model 的 JSON"""
    schema = model_class.model_json_schema()

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1024,
        tools=[{
            "name": "extract_data",
            "description": f"從文字中提取結構化資料",
            "input_schema": schema
        }],
        tool_choice={"type": "tool", "name": "extract_data"},
        messages=[{"role": "user", "content": text}]
    )

    for block in response.content:
        if block.type == "tool_use":
            return model_class(**block.input)   # Pydantic 自動驗證

# 使用
report = parse_with_pydantic(ticket_text, BugReport)
print(report.priority)        # "critical"
print(report.model_dump())    # 轉成 dict
print(report.model_dump_json()) # 轉成 JSON 字串
```

---

## 四、Java Spring Boot 整合

Java 後端直接消費 Claude 的 JSON 輸出：

```java
// 定義資料模型
public record BugAnalysis(
    String priority,
    String category,
    String summary,
    boolean requiresBackend,
    boolean requiresFrontend,
    List<String> affectedComponents
) {}

// 呼叫 Claude API（用 RestTemplate 或 WebClient）
@Service
public class ClaudeAnalysisService {
    
    public BugAnalysis analyzeBugReport(String reportText) {
        // 呼叫 Claude API，system prompt 要求 JSON 輸出
        String jsonResponse = callClaudeApi(reportText);
        
        // ObjectMapper 解析
        ObjectMapper mapper = new ObjectMapper();
        return mapper.readValue(jsonResponse, BugAnalysis.class);
    }
}
```

---

## 五、常見 Schema 範例

### 批次分類（多筆）

```python
batch_schema = {
    "type": "object",
    "properties": {
        "results": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "label": {"type": "string", "enum": ["正面", "負面", "中性"]},
                    "confidence": {"type": "number", "minimum": 0, "maximum": 1}
                },
                "required": ["id", "label", "confidence"]
            }
        }
    },
    "required": ["results"]
}
```

### 程式碼分析

```python
code_analysis_schema = {
    "type": "object",
    "properties": {
        "has_sql_injection": {"type": "boolean"},
        "has_xss_risk": {"type": "boolean"},
        "complexity_score": {"type": "integer", "minimum": 1, "maximum": 10},
        "issues": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "line": {"type": "integer"},
                    "severity": {"type": "string", "enum": ["error", "warning", "info"]},
                    "message": {"type": "string"},
                    "suggestion": {"type": "string"}
                },
                "required": ["line", "severity", "message"]
            }
        }
    },
    "required": ["has_sql_injection", "has_xss_risk", "issues"]
}
```

---

## 四（新）、原生 Structured Outputs（推薦，2025 年底發布）

Anthropic 已內建 Structured Output，保證輸出符合 JSON Schema，不需要 Tool Use 技巧：

```python
from pydantic import BaseModel
import anthropic

client = anthropic.Anthropic()

# 方式 A：用 Pydantic model（最簡潔，推薦）
class BugAnalysis(BaseModel):
    priority: str       # "critical" / "high" / "medium" / "low"
    category: str
    summary: str
    requires_backend: bool
    requires_frontend: bool

response = client.messages.parse(
    model="claude-sonnet-4-6",
    max_tokens=1024,
    messages=[{"role": "user", "content": f"分析這個 bug：{ticket_text}"}],
    output_format=BugAnalysis,    # ← 直接傳 Pydantic class
)

result = response.parsed_output   # 直接是 BugAnalysis instance
print(result.priority)            # "critical"
print(result.model_dump())        # {'priority': 'critical', ...}
```

```python
# 方式 B：直接用 JSON Schema（不需要 Pydantic）
response = client.messages.create(
    model="claude-sonnet-4-6",
    max_tokens=1024,
    messages=[{"role": "user", "content": ticket_text}],
    output_config={
        "format": {
            "type": "json_schema",
            "schema": ticket_schema    # 直接放 JSON Schema dict
        }
    }
)
import json
result = json.loads(response.content[0].text)
```

> **不再需要** beta header，也不需要 Tool Use 技巧，官方直接支援 ✅

---

## 動手練習

1. 用 Pydantic 定義一個 `JiraTicket` model，包含所有你工作中常用的欄位
2. 貼幾個 bug 描述文字，讓 Claude 自動分類和估時
3. 接進你的 Spring Boot 後端：讓 API 接收文字，回傳 Claude 分析的 JSON
