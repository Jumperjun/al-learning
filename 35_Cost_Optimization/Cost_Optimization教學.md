# Cost Optimization 完整教學（AI 費用優化）

Claude API 費用依 token 計算。不優化的話，使用量一大費用會讓人嚇一跳。
這章整合所有省錢技術，讓你花最少錢得到最好效果。

---

## 費用計算基礎（2026 年）

| 模型 | 輸入 token | 輸出 token |
|------|-----------|-----------|
| claude-opus-4-7 | $5 / 1M | $25 / 1M |
| claude-sonnet-4-6 | $3 / 1M | $15 / 1M |
| claude-haiku-4-5-20251001 | $1 / 1M | $5 / 1M |

> 各模型輸出 token 均為輸入的 5 倍。快取命中後輸入只要 10%，Batch API 整體再 -50%。

> **快速估算**：1000 字約 1333 tokens，問答一次約 500-2000 tokens

---

## 一、選對模型（最省錢的決定）

不是所有任務都需要最好的模型：

```python
import anthropic

client = anthropic.Anthropic()

# 模型路由策略
def get_model(task_type: str) -> str:
    MODEL_MAP = {
        # Haiku（便宜 12x）：簡單分類、格式轉換、摘要
        "classify": "claude-haiku-4-5-20251001",
        "summarize": "claude-haiku-4-5-20251001",
        "translate": "claude-haiku-4-5-20251001",
        "format_json": "claude-haiku-4-5-20251001",

        # Sonnet（均衡）：一般問答、程式碼、分析
        "code_review": "claude-sonnet-4-6",
        "explain": "claude-sonnet-4-6",
        "debug": "claude-sonnet-4-6",

        # Opus（最強但最貴）：複雜架構、重大決策
        "architecture": "claude-opus-4-7",
        "security_audit": "claude-opus-4-7",
    }
    return MODEL_MAP.get(task_type, "claude-haiku-4-5-20251001")

# 實際分類
def classify_jira(description: str) -> str:
    """分類 Jira ticket（用 Haiku 就夠了）"""
    response = client.messages.create(
        model=get_model("classify"),  # Haiku
        max_tokens=20,               # 只需要一個詞
        messages=[{
            "role": "user",
            "content": f"分類（只回答：bug/feature/improvement）：{description[:200]}"
        }]
    )
    return response.content[0].text.strip()
```

**省錢幅度：同任務改用 Haiku 可省 85-95%**

---

## 二、Prompt Caching（最重要的技術）

重複使用的長 system prompt 加 `cache_control`，第二次起費用只要 10%：

```python
# 系統提示（1000+ tokens 才值得快取）
LONG_SYSTEM_PROMPT = """
你是 Java Spring Boot 和 React 全棧工程師助理。

## 公司開發規範
[很長的開發規範... 2000 tokens]

## 程式碼風格
[很長的程式碼風格說明... 1500 tokens]

## 常見問題解答
[很長的 FAQ... 1000 tokens]
"""

def ask_with_cache(question: str) -> str:
    response = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=500,
        system=[{
            "type": "text",
            "text": LONG_SYSTEM_PROMPT,
            "cache_control": {"type": "ephemeral"}  # ← 快取這個！
        }],
        messages=[{"role": "user", "content": question}]
    )

    # 確認快取狀態
    usage = response.usage
    cache_read = getattr(usage, "cache_read_input_tokens", 0)
    cache_created = getattr(usage, "cache_creation_input_tokens", 0)

    if cache_read > 0:
        print(f"✅ 快取命中：省了 {cache_read * 0.9 * 0.25 / 1_000_000:.4f} USD")
    elif cache_created > 0:
        print(f"📝 建立快取：{cache_created} tokens")

    return response.content[0].text

# 第一次：建立快取（全額）
# 第二次起：讀取快取（只要 10%）
for i in range(5):
    answer = ask_with_cache(f"問題 {i+1}：如何處理 CORS？")
```

---

## 三、限制 Output 長度

輸出 token 比輸入貴 5 倍，能限制就限制：

```python
def classify_only(text: str) -> str:
    """只要分類結果，不要解釋"""
    response = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=5,   # ← 只需要 1-2 個詞，設 5 就夠
        messages=[{
            "role": "user",
            "content": f"分類（bug/feature/improvement，只回答一個詞）：{text}"
        }]
    )
    return response.content[0].text

def summarize_short(text: str) -> str:
    """要求短摘要，避免輸出過長"""
    response = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=100,   # 限制 100 tokens
        messages=[{
            "role": "user",
            "content": f"用 50 字以內摘要：{text}"  # prompt 也說明要短
        }]
    )
    return response.content[0].text
```

---

## 四、Batch API（非即時任務省 50%）

不需要即時回應的任務，用 Batch API：

```python
from anthropic import Anthropic
import anthropic

client = Anthropic()

def batch_classify_tickets(tickets: list[dict]) -> dict:
    """批次分類大量 Jira tickets，費用只要一半"""
    requests = [
        {
            "custom_id": f"ticket-{t['id']}",
            "params": anthropic.types.message_create_params.MessageCreateParamsNonStreaming(
                model="claude-haiku-4-5-20251001",
                max_tokens=10,
                messages=[{
                    "role": "user",
                    "content": f"分類（bug/feature/improvement）：{t['summary'][:200]}"
                }]
            )
        }
        for t in tickets
    ]

    batch = client.messages.batches.create(requests=requests)
    print(f"Batch 建立：{batch.id}（-50% 費用）")

    return batch.id

# 適合場景：
# - 每日批次分析 100 個新 tickets
# - 非即時的摘要任務
# - 定期的報告生成
```

---

## 五、壓縮 Prompt

```python
def compress_code_for_ai(code: str, max_chars: int = 3000) -> str:
    """送給 AI 前先壓縮程式碼"""
    lines = code.split("\n")
    compressed = []

    for line in lines:
        stripped = line.strip()

        # 跳過純空行
        if not stripped:
            continue

        # 跳過純註解（但保留 TODO 和重要說明）
        if stripped.startswith("//") and not any(kw in stripped for kw in ["TODO", "FIXME", "IMPORTANT", "BUG"]):
            continue

        compressed.append(line)

    result = "\n".join(compressed)

    # 如果還是太長，截斷
    if len(result) > max_chars:
        result = result[:max_chars] + "\n// ... [截斷] ..."

    return result

# 效果：通常能減少 20-40% 的 token
original = read_java_file("UserService.java")
compressed = compress_code_for_ai(original)
print(f"壓縮：{len(original)} → {len(compressed)} 字元")
```

---

## 六、費用監控 Dashboard

```python
import json
from pathlib import Path
from datetime import datetime, timedelta

def daily_cost_report(log_file: str = "ai_calls.jsonl") -> str:
    """生成每日費用報告"""
    today = datetime.now().date()
    records = []

    with open(log_file, encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            date = datetime.fromisoformat(r["timestamp"]).date()
            if date == today:
                records.append(r)

    if not records:
        return "今日無 AI 呼叫記錄"

    total_cost = sum(r["cost_usd"] for r in records)
    by_model = {}
    by_feature = {}

    for r in records:
        by_model[r["model"]] = by_model.get(r["model"], 0) + r["cost_usd"]
        by_feature[r["feature"]] = by_feature.get(r["feature"], 0) + r["cost_usd"]

    report = f"""=== {today} AI 費用報告 ===
總費用：${total_cost:.4f} USD
呼叫次數：{len(records)}

各模型費用：
{chr(10).join(f'  {m}: ${c:.4f}' for m, c in sorted(by_model.items(), key=lambda x: -x[1]))}

各功能費用：
{chr(10).join(f'  {f}: ${c:.4f}' for f, c in sorted(by_feature.items(), key=lambda x: -x[1]))}

每次平均費用：${total_cost/len(records):.5f} USD"""

    return report
```

---

## 七、省錢策略總覽

| 策略 | 省錢幅度 | 難度 | 適用場景 |
|------|---------|------|---------|
| **Haiku 替換 Sonnet** | -85% | ⭐ | 分類、摘要等簡單任務 |
| **Prompt Caching** | -90%（快取部分）| ⭐⭐ | 有長 system prompt 的任務 |
| **Batch API** | -50% | ⭐⭐ | 非即時的批次任務 |
| **限制 max_tokens** | -20~60% | ⭐ | 只需要短回答的任務 |
| **壓縮 Prompt** | -20~40% | ⭐⭐ | 要送大量程式碼 |
| **RAG（只送相關部分）** | -50~80% | ⭐⭐⭐ | 大型知識庫查詢 |
| **Cache hit rate 優化** | 看狀況 | ⭐⭐⭐ | 高頻重複呼叫 |

---

## 動手練習

1. 分析 `ai_calls.jsonl`，找出哪個功能費用最高
2. 把最貴的功能改用 Haiku，比較回答品質是否仍可接受
3. 為有長 system prompt 的功能加 Prompt Caching，觀察 cache hit rate
