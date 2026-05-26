# Context Management 完整教學

Claude 的 context window 是 1M tokens，但不代表你可以無限塞東西進去：
1. token 越多 → 費用越高
2. 超過限制 → API 報錯，程式崩潰
3. context 太長 → Claude 品質下降（「Lost in the Middle」問題）

---

## 一、計算 Token 數量

```python
import anthropic

client = anthropic.Anthropic()

def count_tokens(messages: list[dict], model: str = "claude-sonnet-4-6") -> int:
    """計算訊息的 token 數量（不實際發送）"""
    response = client.beta.messages.count_tokens(
        model=model,
        messages=messages
    )
    return response.input_tokens

# 使用
messages = [{"role": "user", "content": "這是一段很長的程式碼..."}]
tokens = count_tokens(messages)
print(f"這個請求需要 {tokens} tokens（約 ${tokens * 3 / 1_000_000:.4f} USD）")

# 常見模型限制
LIMITS = {
    "claude-opus-4-7": 200_000,
    "claude-sonnet-4-6": 200_000,
    "claude-haiku-4-5-20251001": 200_000,
}
```

---

## 二、Sliding Window（滑動視窗）

長對話不要全部送，只送最近的 N 輪：

```python
from typing import TypedDict

class ConversationManager:
    """管理對話歷史，自動截斷過長的 context"""

    def __init__(self, max_tokens: int = 50_000, model: str = "claude-sonnet-4-6"):
        self.max_tokens = max_tokens
        self.model = model
        self.messages: list[dict] = []

    def add_message(self, role: str, content: str):
        self.messages.append({"role": role, "content": content})
        self._trim_if_needed()

    def _trim_if_needed(self):
        """如果超過 token 限制，刪除最舊的訊息（保留第一輪）"""
        while len(self.messages) > 2:
            tokens = count_tokens(self.messages, self.model)
            if tokens <= self.max_tokens:
                break
            # 刪除第二和第三條（保留第一條 user 訊息作為 context 錨點）
            self.messages.pop(1)
            if len(self.messages) > 1:
                self.messages.pop(1)

    def get_messages(self) -> list[dict]:
        return self.messages

# 使用
conv = ConversationManager(max_tokens=20_000)
conv.add_message("user", "你好")
conv.add_message("assistant", "你好！有什麼可以幫你的？")
conv.add_message("user", "幫我看這段程式碼..." + "x" * 10000)
# 自動截斷
```

---

## 三、對話摘要（Summarization）

對話太長時，把舊的部分壓縮成摘要：

```python
def summarize_conversation(messages: list[dict]) -> str:
    """把對話歷史壓縮成摘要"""
    conversation_text = "\n".join(
        f"{m['role'].upper()}: {m['content'][:500]}"
        for m in messages
    )

    response = client.messages.create(
        model="claude-haiku-4-5-20251001",  # 用便宜模型做摘要
        max_tokens=500,
        messages=[{
            "role": "user",
            "content": f"""以下是一段對話歷史，請摘要成 3-5 個重點：
- 使用者的主要問題
- 已解決的事項
- 待解決的事項
- 重要的程式碼或決定

對話：
{conversation_text}"""
        }]
    )
    return response.content[0].text

class SmartConversationManager:
    """帶摘要功能的對話管理器"""

    def __init__(self, max_tokens: int = 30_000, summary_threshold: int = 25_000):
        self.max_tokens = max_tokens
        self.summary_threshold = summary_threshold
        self.messages: list[dict] = []
        self.summary: str = ""  # 舊對話的摘要

    def add_exchange(self, user_msg: str, assistant_msg: str):
        self.messages.append({"role": "user", "content": user_msg})
        self.messages.append({"role": "assistant", "content": assistant_msg})

        tokens = count_tokens(self.messages)
        if tokens > self.summary_threshold:
            self._compress()

    def _compress(self):
        """把前半段對話壓縮成摘要"""
        half = len(self.messages) // 2
        old_messages = self.messages[:half]
        self.messages = self.messages[half:]

        new_summary = summarize_conversation(old_messages)
        self.summary = f"{self.summary}\n{new_summary}".strip()
        print(f"✂️ 對話已壓縮，保留最近 {len(self.messages)} 條訊息")

    def get_messages_with_summary(self) -> list[dict]:
        """回傳帶摘要的訊息清單"""
        if not self.summary:
            return self.messages

        # 把摘要作為第一條訊息
        return [
            {"role": "user", "content": f"[對話歷史摘要]\n{self.summary}\n\n以上是我們之前的討論。"},
            {"role": "assistant", "content": "我記得我們之前討論的內容，請繼續。"},
            *self.messages
        ]
```

---

## 四、選擇性載入（只送相關部分）

不要把整個程式庫都塞進去，用 RAG 找相關的部分：

```python
def smart_code_review(question: str, codebase_index) -> str:
    """只搜尋相關程式碼，不送整個 repo"""

    # ❌ 壞的做法：
    # all_code = read_entire_repo()  # 可能幾十萬 token
    # response = client.messages.create(messages=[{"role":"user","content": all_code + question}])

    # ✅ 好的做法：用向量搜尋找相關程式碼
    relevant_files = codebase_index.search(question, top_k=5)
    context = "\n\n".join(f"// {f['path']}\n{f['content']}" for f in relevant_files)

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1024,
        messages=[{
            "role": "user",
            "content": f"相關程式碼：\n{context}\n\n問題：{question}"
        }]
    )
    return response.content[0].text
```

---

## 五、Token 優化技巧

| 技巧 | 效果 | 說明 |
|------|------|------|
| **Prompt Caching** | -90% 快取部分費用 | 重複的 system prompt 加 `cache_control` |
| **壓縮 system prompt** | -20~40% | 刪除廢話，用精確語言 |
| **只送必要欄位** | -30~60% | JSON 資料只送 AI 需要的欄位 |
| **限制 output 長度** | 直接省錢 | 設合理的 `max_tokens` |
| **用 Haiku 做簡單任務** | -80% token 費用 | 分類、摘要不需要 Sonnet |

```python
# 壓縮 JSON 再送（只送需要的欄位）
def compress_jira_ticket(full_ticket: dict) -> dict:
    """只保留 AI 需要分析的欄位"""
    return {
        "title": full_ticket["summary"],
        "desc": full_ticket["description"][:500],  # 截斷太長的描述
        "type": full_ticket["issuetype"]["name"],
        "priority": full_ticket.get("priority", {}).get("name", "None"),
        # 不送：attachments, watchers, history, 自訂欄位...
    }
```

---

## 六、「Lost in the Middle」問題

當 context 很長時，Claude 對中間部分的注意力會降低。

```
最重要的內容放在：開頭 ✅ 或 結尾 ✅
不要放在：中間 ❌
```

```python
# 把最重要的資訊放在最後
def build_prompt(background: str, data: str, question: str) -> str:
    return f"""{background}

相關資料：
{data}

---
重要：{question}"""   # ← 問題放最後，離回答最近
```

---

## 動手練習

1. 用 `count_tokens()` 計算你目前 AI 功能的 token 使用量
2. 在一個長對話場景下，實作 `SmartConversationManager`
3. 測試：把關鍵資訊放在中間 vs 放在最後，回答品質有沒有差異
