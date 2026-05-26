# AI Observability 完整教學（監控與可觀測性）

AI 上了 production，你需要知道：
- 每次呼叫花了多少錢？
- Claude 回答了什麼？（方便 debug）
- 哪個功能最慢？最貴？
- 回答品質有沒有退步？

---

## 一、自己實作基本 Logging（零依賴）

最簡單的起點，不需要任何第三方工具：

```python
# -*- coding: utf-8 -*-
import anthropic
import json
import time
from datetime import datetime
from pathlib import Path
from functools import wraps

client = anthropic.Anthropic()

class AILogger:
    """最簡單的 AI 呼叫記錄器"""

    def __init__(self, log_file: str = "ai_calls.jsonl"):
        self.log_file = Path(log_file)

    def log(self, feature: str, model: str, input_tokens: int,
            output_tokens: int, latency_ms: float, success: bool,
            prompt_preview: str = "", response_preview: str = ""):

        # 計算費用（2026 年定價）
        RATES = {
            "claude-opus-4-7":           (5, 25),
            "claude-sonnet-4-6":         (3, 15),
            "claude-haiku-4-5-20251001": (1,  5),
        }
        in_rate, out_rate = RATES.get(model, (3, 15))
        input_cost = input_tokens * in_rate / 1_000_000
        output_cost = output_tokens * out_rate / 1_000_000

        record = {
            "timestamp": datetime.now().isoformat(),
            "feature": feature,
            "model": model,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "latency_ms": round(latency_ms, 1),
            "cost_usd": round(input_cost + output_cost, 6),
            "success": success,
            "prompt_preview": prompt_preview[:200],
            "response_preview": response_preview[:200]
        }

        with open(self.log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

logger = AILogger()

def tracked(feature: str):
    """Decorator：自動記錄每次 Claude 呼叫"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            start = time.time()
            try:
                result = func(*args, **kwargs)
                # 假設 result 是 anthropic response 物件
                if hasattr(result, "usage"):
                    latency = (time.time() - start) * 1000
                    logger.log(
                        feature=feature,
                        model=result.model,
                        input_tokens=result.usage.input_tokens,
                        output_tokens=result.usage.output_tokens,
                        latency_ms=latency,
                        success=True
                    )
                return result
            except Exception as e:
                latency = (time.time() - start) * 1000
                logger.log(feature=feature, model="unknown",
                           input_tokens=0, output_tokens=0,
                           latency_ms=latency, success=False)
                raise
        return wrapper
    return decorator

# 使用
@tracked("jira_triage")
def classify_jira_ticket(description: str):
    return client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=100,
        messages=[{"role": "user", "content": f"分類：{description}"}]
    )
```

---

## 二、統計分析

```python
def analyze_logs(log_file: str = "ai_calls.jsonl") -> dict:
    """分析 AI 呼叫日誌"""
    records = []
    with open(log_file, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                records.append(json.loads(line))

    if not records:
        return {}

    total_cost = sum(r["cost_usd"] for r in records)
    total_calls = len(records)
    success_rate = sum(1 for r in records if r["success"]) / total_calls * 100
    avg_latency = sum(r["latency_ms"] for r in records) / total_calls

    # 按功能統計
    by_feature = {}
    for r in records:
        feat = r["feature"]
        if feat not in by_feature:
            by_feature[feat] = {"calls": 0, "cost": 0, "latency": []}
        by_feature[feat]["calls"] += 1
        by_feature[feat]["cost"] += r["cost_usd"]
        by_feature[feat]["latency"].append(r["latency_ms"])

    feature_stats = {
        feat: {
            "calls": d["calls"],
            "total_cost_usd": round(d["cost"], 4),
            "avg_latency_ms": round(sum(d["latency"]) / len(d["latency"]), 1)
        }
        for feat, d in by_feature.items()
    }

    print(f"=== AI 呼叫統計 ===")
    print(f"總呼叫次數：{total_calls}")
    print(f"總費用：${total_cost:.4f} USD")
    print(f"成功率：{success_rate:.1f}%")
    print(f"平均延遲：{avg_latency:.0f}ms")
    print(f"\n各功能費用：")
    for feat, stats in sorted(feature_stats.items(), key=lambda x: -x[1]["total_cost_usd"]):
        print(f"  {feat}: ${stats['total_cost_usd']} ({stats['calls']} 次, {stats['avg_latency_ms']}ms)")

    return feature_stats
```

---

## 三、Langfuse（開源 AI 監控平台，推薦）

```bash
pip install langfuse
```

```python
from langfuse import Langfuse
from langfuse.decorators import observe, langfuse_context

# 設定
langfuse = Langfuse(
    public_key="pk-lf-xxx",
    secret_key="sk-lf-xxx",
    host="https://cloud.langfuse.com"  # 或自架
)

# 用 @observe decorator 自動追蹤
@observe()
def classify_ticket(description: str) -> str:
    response = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=100,
        messages=[{"role": "user", "content": f"分類：{description}"}]
    )

    # 記錄額外資訊
    langfuse_context.update_current_observation(
        input=description,
        output=response.content[0].text,
        usage={
            "input": response.usage.input_tokens,
            "output": response.usage.output_tokens
        },
        metadata={"feature": "jira_triage"}
    )

    return response.content[0].text

# Langfuse Dashboard 會顯示：
# - 每次呼叫的 prompt / response / token / 費用
# - 追蹤整個 Agent 的執行鏈
# - 回答品質評分趨勢
```

---

## 四、成本警報

```python
import smtplib
from email.mime.text import MIMEText

DAILY_BUDGET_USD = 5.0   # 每日預算

def check_budget():
    """每天執行一次，超過預算就發警報"""
    today = datetime.now().strftime("%Y-%m-%d")
    records = []
    with open("ai_calls.jsonl", encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            if r["timestamp"].startswith(today):
                records.append(r)

    today_cost = sum(r["cost_usd"] for r in records)

    if today_cost > DAILY_BUDGET_USD:
        print(f"⚠️ 警報：今日 AI 費用 ${today_cost:.2f} 超過預算 ${DAILY_BUDGET_USD}")
        # 發 email / Slack 通知
```

---

## 五、重要監控指標

| 指標 | 說明 | 警戒標準 |
|------|------|---------|
| **P95 延遲** | 95% 的呼叫在這時間內完成 | > 5 秒要優化 |
| **成功率** | 沒有 API 錯誤的比例 | < 99% 要調查 |
| **每日費用** | 所有呼叫的總花費 | 設定預算上限 |
| **Cache hit rate** | Prompt cache 的命中率 | < 50% 要優化 cache |
| **Token 效率** | output_tokens / input_tokens | 太低代表 prompt 太長 |

---

## 動手練習

1. 在你的 AI 功能加上 `@tracked` decorator，記錄 1 天的呼叫
2. 用 `analyze_logs()` 找出最貴的功能
3. 安裝 Langfuse 本地版（`docker-compose up`），試用圖形化介面
