# Python AI 參數說明

在 Python 裡呼叫 `client.messages.create()` 時，有四個參數對輸出品質、速度、成本影響最大。

---

## 一、temperature（創意程度）

### 原理

`temperature` 控制 token 選擇的隨機性：
- `0` — 每次幾乎相同，選最高機率的 token
- `1` — 最隨機，低機率的 token也有機會被選中

### 用法

```python
response = client.messages.create(
    model="claude-haiku-4-5-20251001",
    max_tokens=200,
    temperature=0,          # 0.0 ~ 1.0
    messages=[{"role": "user", "content": "你的問題"}]
)
```

### 選擇指南

| temperature | 適用場景 | 原因 |
|-------------|---------|------|
| `0` | 程式碼生成、SQL 查詢、格式化輸出 | 需要確定性和正確性 |
| `0.3` | 摘要、翻譯、分類 | 需要一致性但允許少量變化 |
| `0.7` | 文案撰寫、解釋說明 | 平衡創意與準確 |
| `1.0` | 頭腦風暴、創意寫作、角色扮演 | 需要多樣性 |

---

## 二、Prompt Caching（省錢關鍵）

### 原理

每次 API 呼叫都要處理輸入 token（要錢）。
如果每次都帶同樣的長 system prompt，加上 `cache_control` 後：
- **第一次**：建立快取（`cache_creation_input_tokens`）
- **之後**：直接讀快取，費用只要原本的 **10%**（`cache_read_input_tokens`）

快取 TTL = **1 小時**（`ephemeral` 類型，2025 年更新）

### 用法

```python
response = client.messages.create(
    model="claude-haiku-4-5-20251001",
    max_tokens=200,
    system=[
        {
            "type": "text",
            "text": "你的長 system prompt（規則、說明文件、角色設定...）",
            "cache_control": {"type": "ephemeral"}   # ← 標記這段可以快取
        }
    ],
    messages=[{"role": "user", "content": "問題"}]
)

# 查看快取使用情況
print(f"建立快取：{response.usage.cache_creation_input_tokens} tokens")
print(f"讀取快取：{response.usage.cache_read_input_tokens} tokens")
```

### 什麼時候值得用？

- System prompt 超過 1024 tokens（快取有最小閾值）
- 同一個 system prompt 會重複使用多次
- 例如：客服機器人的規則手冊、程式碼庫說明、遊戲的世界觀設定

---

## 三、Streaming（即時輸出）

### 原理

`client.messages.create()` 是等 Claude 生成完整回答後才回傳（可能等幾秒）。
`client.messages.stream()` 讓 Claude 每生成幾個 token 就立刻送出，使用者能即時看到輸出。

### 用法

```python
# 一次性輸出（等到全部完成才顯示）
response = client.messages.create(
    model="claude-haiku-4-5-20251001",
    max_tokens=300,
    messages=[{"role": "user", "content": "問題"}]
)
print(response.content[0].text)

# Streaming（邊生成邊顯示）
with client.messages.stream(
    model="claude-haiku-4-5-20251001",
    max_tokens=300,
    messages=[{"role": "user", "content": "問題"}]
) as stream:
    for text in stream.text_stream:
        print(text, end="", flush=True)
print()  # 最後換行
```

### 實際差異

| | 一次性 | Streaming |
|-|--------|-----------|
| 第一個字出現 | 等全部完成（數秒）| 幾百毫秒內 |
| 總時間 | 相同 | 相同 |
| 費用 | 相同 | 相同 |
| 使用者體驗 | 感覺很慢 | 感覺很快 |

> 建議：所有互動式應用都用 streaming，費用完全一樣，體驗好很多。

---

## 四、Extended Thinking（深度推理）

### 原理

加上 `thinking` 參數後，Claude 會先用一段「草稿空間」自言自語地分析問題，
最後才輸出答案。這個思考過程對使用者可見（`block.type == "thinking"`）。

適合：需要多步驟推理的問題（架構設計、複雜 bug 分析、重要決策）。
不適合：簡單問答（浪費 token，且有最低 budget 限制）。

### 用法

```python
response = client.messages.create(
    model="claude-sonnet-4-6",       # thinking 需要 Sonnet 或 Opus
    max_tokens=8000,                  # 必須夠大（>= budget_tokens + 答案長度）
    thinking={
        "type": "enabled",
        "budget_tokens": 5000         # Claude 最多用這些 token 思考
    },
    messages=[{"role": "user", "content": "複雜問題"}]
)

for block in response.content:
    if block.type == "thinking":
        # 顯示思考過程（可選，可能很長）
        preview = block.thinking[:300] + "..." if len(block.thinking) > 300 else block.thinking
        print(f"[思考過程]\n{preview}\n")
    elif block.type == "text":
        print(f"[回答]\n{block.text}")
```

### 注意事項

- `max_tokens` 必須 > `budget_tokens`（建議至少多 2000）
- `budget_tokens` 越大 → 思考越深入，但費用越高
- 使用 thinking 時，`temperature` 必須設為 `1`（或不設，預設就是 1）
- 只有 Sonnet 和 Opus 支援（Haiku 不支援）

### budget_tokens 選擇建議

| 場景 | budget_tokens |
|------|--------------|
| 一般技術問題 | 1000~3000 |
| 複雜架構設計 | 5000~10000 |
| 最困難的推理 | 10000~16000 |

---

## 組合使用範例

Caching + Streaming + 固定 temperature：

```python
# -*- coding: utf-8 -*-
import anthropic
from dotenv import load_dotenv
from pathlib import Path

load_dotenv(Path(__file__).parent.parent / ".env")
client = anthropic.Anthropic()

SYSTEM_RULES = """
你是一個 Python 程式碼審查助理。
審查時請檢查：安全性、效能、可讀性、是否符合 PEP 8。
回應使用繁體中文。
""".strip()

def review_code(code: str):
    with client.messages.stream(
        model="claude-haiku-4-5-20251001",
        max_tokens=500,
        temperature=0,                          # 程式碼分析用確定性輸出
        system=[{
            "type": "text",
            "text": SYSTEM_RULES,
            "cache_control": {"type": "ephemeral"}   # 快取 system prompt
        }],
        messages=[{"role": "user", "content": f"請審查以下程式碼：\n\n```python\n{code}\n```"}]
    ) as stream:
        for text in stream.text_stream:
            print(text, end="", flush=True)
    print()

if __name__ == "__main__":
    sample = """
def get_user(id):
    conn = sqlite3.connect('db.sqlite')
    result = conn.execute(f"SELECT * FROM users WHERE id = {id}")
    return result.fetchone()
"""
    review_code(sample)
```

---

## 動手練習

### 練習：比較 temperature 對程式碼生成的影響

用 `temperature=0` 和 `temperature=1` 各問一次：
「請幫我寫一個 Python function，輸入一個清單，回傳去除重複後的清單。」

觀察：兩次的函數名稱、實作方式是否相同？

<details>
<summary>提示</summary>

```python
for temp in [0, 1.0]:
    response = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=200,
        temperature=temp,
        messages=[{"role": "user", "content": "請幫我寫一個 Python function，輸入一個清單，回傳去除重複後的清單。"}]
    )
    print(f"\n--- temperature={temp} ---")
    print(response.content[0].text)
```

</details>
