# Vision 完整教學

Claude 可以直接「看」圖片並回答問題——分析截圖、讀取圖表、辨識文字、理解圖表。

---

## 零、支援的多媒體類型

| 類型 | 傳送方式 | `type` 值 |
|------|---------|----------|
| JPEG / PNG / GIF / WebP | base64 或 URL | `"image"` |
| PDF 文件 | base64 或 file_id（Files API）| `"document"` |

> PDF 不用 `"image"` type，改用 `"document"`，範例見下方。

---

## 一、兩種傳圖方式

### 方式 1：Base64 編碼（本地圖片）

```python
import base64
import anthropic

client = anthropic.Anthropic()

# 讀取圖片並 base64 編碼
with open("chart.png", "rb") as f:
    image_data = base64.standard_b64encode(f.read()).decode("utf-8")

response = client.messages.create(
    model="claude-sonnet-4-6",
    max_tokens=1024,
    messages=[
        {
            "role": "user",
            "content": [
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "image/png",   # 支援：image/jpeg、image/png、image/gif、image/webp
                        "data": image_data,
                    }
                },
                {
                    "type": "text",
                    "text": "這張圖表顯示什麼趨勢？"
                }
            ]
        }
    ]
)

print(response.content[0].text)
```

### 方式 2：URL（網路圖片）

```python
response = client.messages.create(
    model="claude-sonnet-4-6",
    max_tokens=1024,
    messages=[
        {
            "role": "user",
            "content": [
                {
                    "type": "image",
                    "source": {
                        "type": "url",
                        "url": "https://example.com/chart.png"
                    }
                },
                {"type": "text", "text": "描述這張圖片"}
            ]
        }
    ]
)
```

---

## 二、多張圖片

```python
messages=[
    {
        "role": "user",
        "content": [
            {"type": "text", "text": "比較這兩張截圖的差異："},
            {
                "type": "image",
                "source": {"type": "base64", "media_type": "image/png", "data": img1_b64}
            },
            {"type": "text", "text": "（圖 1：修改前）"},
            {
                "type": "image",
                "source": {"type": "base64", "media_type": "image/png", "data": img2_b64}
            },
            {"type": "text", "text": "（圖 2：修改後）"}
        ]
    }
]
```

---

## 三、常見使用場景

### 圖表分析
```python
"content": [image_block, {"type": "text", "text": "這個折線圖的趨勢如何？最高點在哪裡？"}]
```

### OCR 文字辨識
```python
"content": [image_block, {"type": "text", "text": "請把這張圖片裡的所有文字提取出來，保持原始排版"}]
```

### 程式碼截圖
```python
"content": [image_block, {"type": "text", "text": "請把這段程式碼轉成文字，並找出其中的 bug"}]
```

### UI/設計審查
```python
"content": [image_block, {"type": "text", "text": "這個介面設計有什麼可以改善的地方？從 UX 角度評估"}]
```

### 錯誤截圖除錯
```python
"content": [image_block, {"type": "text", "text": "這個錯誤訊息是什麼意思？怎麼修復？"}]
```

---

## 四、大小與限制

| 限制 | 說明 |
|------|------|
| 單張最大 | 約 5MB（base64 後約 6.7MB） |
| 建議解析度 | 不超過 1568×1568 px |
| 過大圖片 | Claude 會自動縮小，但會消耗更多 token |
| 每次請求最多 | 20 張圖片 |

**圖片 token 計算**：圖片也佔 token（每 750x750 約 1000 tokens），
大圖貴，能壓縮就壓縮。

---

## 五、最佳實踐

```python
from PIL import Image   # pip install Pillow
import io

def resize_for_claude(image_path: str, max_size: int = 1568) -> bytes:
    """縮小圖片以節省 token"""
    img = Image.open(image_path)
    img.thumbnail((max_size, max_size), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()
```

---

---

## 六、PDF 文件（document 類型）

PDF 不是圖片，要用 `"document"` type：

```python
with open("report.pdf", "rb") as f:
    pdf_data = base64.standard_b64encode(f.read()).decode("utf-8")

response = client.messages.create(
    model="claude-sonnet-4-6",
    max_tokens=1024,
    messages=[{
        "role": "user",
        "content": [
            {
                "type": "document",
                "source": {
                    "type": "base64",
                    "media_type": "application/pdf",
                    "data": pdf_data
                }
            },
            {"type": "text", "text": "這份報告的重點是什麼？"}
        ]
    }]
)
```

> 多次查詢同一份 PDF 建議改用 **Files API**（上傳一次拿 file_id，節省傳輸費用）。

---

## 動手練習

1. 對任意截圖問 Claude「這張圖在說什麼？」
2. 用 OCR 功能提取圖片中的文字
3. 同時傳兩張圖，讓 Claude 比較差異
4. 試著傳一份 PDF，問 Claude 其中的重點
