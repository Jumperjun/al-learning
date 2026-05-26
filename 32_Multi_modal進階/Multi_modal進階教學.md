# Multi-modal 進階教學（圖 + 文 + 程式碼組合輸入）

Vision 基礎已在第 09 章介紹，這章專注於實際工作場景的組合應用：
截圖除錯、UI review、設計稿轉程式碼、文件掃描處理。

---

## 一、截圖 + 程式碼一起分析（最實用）

把報錯截圖和程式碼一起送給 Claude，比單純貼錯誤訊息更有效：

```python
# -*- coding: utf-8 -*-
import anthropic
import base64
from pathlib import Path

client = anthropic.Anthropic()

def debug_with_screenshot(
    screenshot_path: str,
    code: str,
    error_message: str = ""
) -> str:
    """把截圖 + 程式碼一起送給 Claude 除錯"""

    # 讀取截圖
    img_data = base64.standard_b64encode(
        Path(screenshot_path).read_bytes()
    ).decode()

    # 組合多媒體訊息
    content = [
        {
            "type": "image",
            "source": {
                "type": "base64",
                "media_type": "image/png",
                "data": img_data
            }
        },
        {
            "type": "text",
            "text": f"""這是出錯的截圖。

程式碼：
```
{code}
```

{f'錯誤訊息：{error_message}' if error_message else ''}

請根據截圖和程式碼，找出問題原因和修復方式。"""
        }
    ]

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1024,
        messages=[{"role": "user", "content": content}]
    )

    return response.content[0].text


# 使用範例
answer = debug_with_screenshot(
    screenshot_path="error_screenshot.png",
    code="SELECT * FROM users WHERE id = " + user_id,
    error_message="SQLException: column 'id' doesn't exist"
)
print(answer)
```

---

## 二、UI 設計稿轉程式碼

把 Figma 截圖或設計稿轉成 React 元件：

```python
def design_to_react(design_image_path: str, component_name: str = "MyComponent") -> str:
    """把設計稿截圖轉成 React TypeScript 元件"""

    img_data = base64.standard_b64encode(
        Path(design_image_path).read_bytes()
    ).decode()

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=3000,
        system="""你是資深前端工程師，專門做 React + TypeScript + Tailwind CSS。
根據設計稿截圖，生成完整可用的 React 元件。

要求：
- 使用 TypeScript，Props 要有完整型別定義
- 使用 Tailwind CSS 做樣式（不用 inline style）
- 元件要是 functional component + hooks
- 顏色和間距要盡量符合設計稿
- 只輸出程式碼，不要解釋""",
        messages=[{
            "role": "user",
            "content": [
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "image/png",
                        "data": img_data
                    }
                },
                {
                    "type": "text",
                    "text": f"把這個設計稿轉成名為 {component_name} 的 React TypeScript 元件："
                }
            ]
        }]
    )

    return response.content[0].text

# 使用
react_code = design_to_react("login_page_design.png", "LoginPage")
Path("LoginPage.tsx").write_text(react_code, encoding="utf-8")
```

---

## 三、多張截圖比較

比較 before/after 截圖，找出 UI 差異：

```python
def compare_ui_screenshots(before_path: str, after_path: str) -> str:
    """比較兩個版本的 UI 截圖"""

    def load_image(path: str) -> dict:
        data = base64.standard_b64encode(Path(path).read_bytes()).decode()
        return {
            "type": "image",
            "source": {"type": "base64", "media_type": "image/png", "data": data}
        }

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1024,
        messages=[{
            "role": "user",
            "content": [
                {"type": "text", "text": "圖一（修改前）："},
                load_image(before_path),
                {"type": "text", "text": "圖二（修改後）："},
                load_image(after_path),
                {"type": "text", "text": """比較這兩個版本的 UI，列出：
1. 視覺上的差異（顏色、大小、位置）
2. 哪個版本 UX 更好？為什麼？
3. 修改後是否有 regression（有東西變差了）？"""}
            ]
        }]
    )

    return response.content[0].text
```

---

## 四、文件掃描 + 資料提取（OCR + 理解）

掃描圖片表格，提取結構化資料：

```python
def extract_table_from_image(image_path: str) -> list[dict]:
    """從截圖中的表格提取結構化資料"""

    img_data = base64.standard_b64encode(Path(image_path).read_bytes()).decode()

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=2000,
        messages=[{
            "role": "user",
            "content": [
                {
                    "type": "image",
                    "source": {"type": "base64", "media_type": "image/png", "data": img_data}
                },
                {
                    "type": "text",
                    "text": """提取這個表格中的所有資料。
輸出 JSON array，每一列是一個物件。
欄位名稱用英文（駝峰式命名）。
只輸出 JSON，不要其他文字。"""
                }
            ]
        }]
    )

    import json
    return json.loads(response.content[0].text)

# 使用：掃描 Jira 截圖，提取 tickets 資料
tickets = extract_table_from_image("jira_screenshot.png")
for ticket in tickets:
    print(ticket)
```

---

## 五、圖表分析（最常見場景）

```python
def analyze_chart(chart_path: str, context: str = "") -> str:
    """分析圖表的趨勢和異常"""

    img_data = base64.standard_b64encode(Path(chart_path).read_bytes()).decode()

    prompt = f"""分析這個圖表：

1. 描述整體趨勢
2. 指出異常或值得注意的地方
3. 給出 1-2 個行動建議

{f'背景資訊：{context}' if context else ''}"""

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=800,
        messages=[{
            "role": "user",
            "content": [
                {
                    "type": "image",
                    "source": {"type": "base64", "media_type": "image/png", "data": img_data}
                },
                {"type": "text", "text": prompt}
            ]
        }]
    )

    return response.content[0].text

# 使用
analysis = analyze_chart(
    "api_response_time.png",
    context="這是過去 7 天的 API 回應時間，正常值應該在 200ms 以內"
)
print(analysis)
```

---

## 六、批次圖片處理

```python
from pathlib import Path

def batch_analyze_screenshots(folder: str, pattern: str = "*.png") -> dict:
    """批次分析資料夾裡的所有截圖"""
    results = {}

    screenshots = list(Path(folder).glob(pattern))
    print(f"找到 {len(screenshots)} 張截圖")

    for screenshot in screenshots:
        print(f"分析：{screenshot.name}")
        img_data = base64.standard_b64encode(screenshot.read_bytes()).decode()

        response = client.messages.create(
            model="claude-haiku-4-5-20251001",   # 批次用便宜模型
            max_tokens=200,
            messages=[{
                "role": "user",
                "content": [
                    {
                        "type": "image",
                        "source": {"type": "base64", "media_type": "image/png", "data": img_data}
                    },
                    {"type": "text", "text": "這張截圖的主要內容是什麼？一句話說明。"}
                ]
            }]
        )

        results[screenshot.name] = response.content[0].text

    return results
```

---

## 動手練習

1. 截一個你工作中遇到的 bug 畫面，連同相關程式碼一起讓 Claude 診斷
2. 截一個你覺得 UX 不好的頁面，讓 Claude 提供改善建議
3. 截一個 Excel/數據表格，讓 Claude 提取成 JSON 並找出異常數據
