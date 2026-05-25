# Files API 完整教學

Files API 讓你把文件上傳到 Anthropic，拿到一個 `file_id`，
之後的請求直接用 `file_id` 引用，不用每次重新傳送整份文件。

---

## 一、上傳檔案

```python
import anthropic

client = anthropic.Anthropic()

# 上傳 PDF
with open("annual_report.pdf", "rb") as f:
    file_obj = client.beta.files.upload(
        file=("annual_report.pdf", f, "application/pdf"),
    )

file_id = file_obj.id
print(f"File ID: {file_id}")   # file_abc123...
```

**支援的 MIME 類型：**
- `application/pdf` — PDF 文件
- `image/jpeg`、`image/png`、`image/webp`、`image/gif` — 圖片
- `text/plain` — 純文字
- `text/csv` — CSV 資料

---

## 二、使用 file_id 發送請求

```python
# 上傳後，用 file_id 引用——不用重新傳送文件
response = client.beta.messages.create(
    model="claude-sonnet-4-6",
    max_tokens=1024,
    messages=[
        {
            "role": "user",
            "content": [
                {
                    "type": "document",
                    "source": {
                        "type": "file",
                        "file_id": file_id     # 直接用 ID，不用 base64
                    }
                },
                {
                    "type": "text",
                    "text": "這份年報的主要財務指標是什麼？"
                }
            ]
        }
    ],
    betas=["files-api-2025-04-14"]   # 需要加 beta header
)

print(response.content[0].text)
```

---

## 三、多次查詢同一份文件

```python
questions = [
    "這份文件的主旨是什麼？",
    "有哪些重要的數字或指標？",
    "結論和建議是什麼？",
]

# file_id 只需要上傳一次
for question in questions:
    response = client.beta.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=512,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "document",
                        "source": {"type": "file", "file_id": file_id}
                    },
                    {"type": "text", "text": question}
                ]
            }
        ],
        betas=["files-api-2025-04-14"]
    )
    print(f"問：{question}")
    print(f"答：{response.content[0].text}\n")
```

---

## 四、管理檔案

```python
# 列出所有上傳的檔案
files = client.beta.files.list()
for f in files.data:
    print(f"{f.id} | {f.filename} | {f.size} bytes")

# 查詢特定檔案的 metadata（注意：方法名稱已更新）
file_info = client.beta.files.retrieve_metadata(file_id)   # 舊版是 retrieve()，已改名
print(f"檔案名稱：{file_info.filename}")
print(f"大小：{file_info.size} bytes")
print(f"建立時間：{file_info.created_at}")

# 下載檔案內容（新功能）
file_content = client.beta.files.download(file_id)
with open("downloaded.pdf", "wb") as f:
    f.write(file_content)

# 刪除檔案（釋放空間）
client.beta.files.delete(file_id)
print("已刪除")
```

---

## 五、搭配 Prompt Caching 使用

Files API + Prompt Caching 雙重節省：

```python
response = client.beta.messages.create(
    model="claude-sonnet-4-6",
    max_tokens=512,
    system=[{
        "type": "text",
        "text": "你是專業的文件分析師，請根據文件內容回答問題。",
        "cache_control": {"type": "ephemeral"}  # 快取 system prompt
    }],
    messages=[
        {
            "role": "user",
            "content": [
                {
                    "type": "document",
                    "source": {"type": "file", "file_id": file_id},
                    "cache_control": {"type": "ephemeral"}  # 也快取文件引用
                },
                {"type": "text", "text": "摘要這份文件"}
            ]
        }
    ],
    betas=["files-api-2025-04-14"]
)
```

---

## 六、Files API vs base64 對比

| | base64 | Files API |
|-|--------|-----------|
| **每次傳輸** | 每次都要傳整份文件 | 只傳 file_id（幾個字元）|
| **適合場景** | 一次性使用 | 多次查詢同一份文件 |
| **上傳成本** | 無 | 一次上傳 |
| **維護** | 無需管理 | 需要記錄 file_id，定期清理 |

---

## 動手練習

1. 上傳一份 PDF（任何文件都可以）
2. 對同一份 PDF 問 3 個不同問題
3. 比較第一次和第三次請求的速度差異（第三次應該更快）
4. 列出所有檔案，然後刪除它
