# Batch API 完整教學

Batch API 讓你一次送出大量請求，Claude 非同步處理，完成後你來取結果。
最多支援 10 萬個請求，費用只要一般 API 的一半。

---

## 核心流程

```
1. 建立 batch（送出所有請求）
2. 等待處理（可能幾分鐘到幾小時）
3. 輪詢狀態（checking / in_progress / ended）
4. 取得結果（逐行 JSONL）
```

---

## 一、建立 Batch

```python
import anthropic

client = anthropic.Anthropic()

# 準備請求清單
requests = []
texts = ["這個產品很好用！", "完全是浪費錢", "還可以，沒什麼特別"]

for i, text in enumerate(texts):
    requests.append(
        anthropic.types.message_create_params.MessageCreateParamsNonStreaming(
            model="claude-haiku-4-5-20251001",
            max_tokens=100,
            messages=[{
                "role": "user",
                "content": f"分析以下評論的情感（正面/負面/中性），只回答一個詞：\n{text}"
            }]
        )
    )

# 建立 batch
batch = client.messages.batches.create(
    requests=[
        {"custom_id": f"req-{i}", "params": req}
        for i, req in enumerate(requests)
    ]
)

print(f"Batch ID: {batch.id}")
print(f"狀態: {batch.processing_status}")   # "in_progress"
```

---

## 二、輪詢狀態

```python
import time

def wait_for_batch(batch_id: str, poll_interval: int = 10):
    """輪詢直到 batch 完成"""
    while True:
        batch = client.messages.batches.retrieve(batch_id)
        status = batch.processing_status
        
        print(f"狀態：{status} | "
              f"成功：{batch.request_counts.succeeded} | "
              f"失敗：{batch.request_counts.errored} | "
              f"剩餘：{batch.request_counts.processing}")
        
        if status == "ended":
            return batch
        
        time.sleep(poll_interval)

batch = wait_for_batch(batch.id)
```

**processing_status 值：**
- `in_progress` — 正在處理
- `canceling` — 正在取消
- `ended` — 完成（可能有成功也有失敗）

---

## 三、取得結果

```python
# 方式 1：串流迭代結果（推薦）
for result in client.messages.batches.results(batch.id):
    custom_id = result.custom_id
    
    if result.result.type == "succeeded":
        text = result.result.message.content[0].text
        print(f"{custom_id}: {text}")
    
    elif result.result.type == "errored":
        error = result.result.error
        print(f"{custom_id} 失敗: {error.type} - {error.message}")

# 方式 2：下載完整結果檔（JSONL）
import httpx
result_url = batch.results_url
response = httpx.get(result_url, headers={"x-api-key": "your-key"})
with open("results.jsonl", "wb") as f:
    f.write(response.content)
```

---

## 四、列出和取消

```python
# 列出所有 batch
for batch in client.messages.batches.list():
    print(f"{batch.id} | {batch.processing_status} | {batch.created_at}")

# 取消 batch（只能在 in_progress 時取消）
client.messages.batches.cancel(batch_id)

# 刪除已完成的 batch
client.messages.batches.delete(batch_id)
```

---

## 五、搭配 Prompt Caching 疊加折扣

Batch API（-50%）可以和 Prompt Caching（-90% 快取部分）一起用：

```python
requests.append(
    anthropic.types.message_create_params.MessageCreateParamsNonStreaming(
        model="claude-haiku-4-5-20251001",
        max_tokens=100,
        system=[{
            "type": "text",
            "text": "你是情感分析專家。只回答「正面」、「負面」或「中性」。",
            "cache_control": {"type": "ephemeral"}  # 快取 system prompt
        }],
        messages=[{"role": "user", "content": f"分析：{text}"}]
    )
)
```

---

## 六、限制

| 限制 | 值 |
|------|-----|
| 單次最多請求數 | 100,000 |
| 單次最大輸入 | 256MB |
| 結果保留期限 | 29 天 |
| 同時進行的 batch | 無明確上限 |

---

## 動手練習

建立一個 batch，對 10 個不同的 Python 函數（一行一個）做「這個函數做什麼？」的摘要，
比較 Batch API 和一般 API 的費用差異（查看 `usage` 欄位）。
