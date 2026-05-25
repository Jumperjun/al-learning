# Server-side Tools 完整教學

Anthropic 提供三種「代管工具」——你不需要實作任何邏輯，
只要在請求裡宣告工具名稱，Claude 就能使用，由 Anthropic 的伺服器負責執行。

---

## 一、web_search（網路搜尋）

讓 Claude 即時搜尋網路，取得最新資訊（解決訓練資料截止日期問題）。

### 版本選擇

| 版本 | type 字串 | 特色 |
|------|----------|------|
| 新版（推薦） | `web_search_20260209` | 支援動態過濾，需搭配 `code_execution` |
| 舊版 | `web_search_20250305` | 無額外依賴，較簡單 |

```python
import anthropic

client = anthropic.Anthropic()

# 新版（動態過濾，需同時宣告 code_execution）
response = client.messages.create(
    model="claude-sonnet-4-6",
    max_tokens=1024,
    tools=[
        {"type": "web_search_20260209", "name": "web_search"},
        {"type": "code_execution_20250522", "name": "code_execution"},  # 新版必需
    ],
    messages=[{
        "role": "user",
        "content": "Claude Sonnet 4.6 的最新功能有哪些？"
    }]
)

# Claude 會自動搜尋並整合結果
print(response.content[-1].text)
```

```python
# 舊版（單獨使用，較簡單）
response = client.messages.create(
    model="claude-sonnet-4-6",
    max_tokens=1024,
    tools=[{"type": "web_search_20250305", "name": "web_search"}],
    messages=[{"role": "user", "content": "Claude Sonnet 4.6 的最新功能有哪些？"}]
)
```

**費用**：除了 token 費用，每次搜尋另計（約 $10/1000 次搜尋）

**進階設定**：
```python
tools=[{
    "type": "web_search_20250305",   # 新版也支援相同設定
    "name": "web_search",
    "max_uses": 3,           # 限制最多搜尋 3 次
    "allowed_domains": ["github.com", "docs.anthropic.com"],  # 只搜特定域名
    "blocked_domains": ["reddit.com"]   # 排除特定域名
}]
```

---

## 二、code_execution（程式碼執行）

讓 Claude 在沙盒 Python 環境裡執行程式碼：資料分析、畫圖、數學計算。

```python
response = client.messages.create(
    model="claude-sonnet-4-6",
    max_tokens=4096,
    tools=[{"type": "code_execution_20250522", "name": "code_execution"}],
    messages=[{
        "role": "user",
        "content": "幫我生成一個 sin 和 cos 的比較圖，x 從 0 到 2π"
    }],
    betas=["interleaved-thinking-2025-05-14"]  # 某些功能需要 beta header
)

# 取得執行結果（可能包含圖片輸出）
for block in response.content:
    if block.type == "text":
        print(block.text)
    elif block.type == "tool_result":
        print("程式碼執行結果：", block.content)
```

**特色**：
- 自帶 numpy、pandas、matplotlib 等常用套件
- 可以上傳資料集（搭配 Files API）
- 沙盒隔離，安全執行
- 執行結果可包含圖片（base64 輸出）

---

## 三、web_fetch（抓取網頁）

讓 Claude 抓取指定 URL 的內容並分析。

```python
response = client.messages.create(
    model="claude-sonnet-4-6",
    max_tokens=2048,
    tools=[{"type": "web_fetch_20250305", "name": "web_fetch"}],  # 需確認最新 type
    messages=[{
        "role": "user",
        "content": "抓取 https://docs.anthropic.com/en/docs/overview 並告訴我主要內容"
    }]
)
print(response.content[-1].text)
```

---

## 四、三種工具組合使用

```python
response = client.messages.create(
    model="claude-sonnet-4-6",
    max_tokens=4096,
    tools=[
        {"type": "web_search_20250305", "name": "web_search"},
        {"type": "code_execution_20250522", "name": "code_execution"},
    ],
    messages=[{
        "role": "user",
        "content": "搜尋台灣最近一週的股市表現，然後用程式碼畫出趨勢圖"
    }]
)
```

Claude 會自動決定：先搜尋取得數據，再用 code_execution 畫圖。

---

## 五、Server-side vs Client-side 工具對比

| 面向 | Server-side（本章） | Client-side（08_Tool_Use）|
|------|-------------------|--------------------------|
| 執行位置 | Anthropic 伺服器 | 你的電腦/伺服器 |
| 實作工作 | 無 | 需要寫函數 |
| 可存取 | 公開資源（網路、Python 環境）| 你的資料庫、私有 API |
| 安全性 | Anthropic 沙盒保護 | 你自己負責 |

---

## 注意事項

1. **工具 type 包含版本號**：`web_search_20250305`，API 升級時需更新
2. **費用疊加**：搜尋工具除了 token 費用還有每次搜尋費
3. **沙盒限制**：`code_execution` 無法存取外部網路或你的本地檔案系統
4. **beta header**：部分工具需要在 `betas` 參數加入對應的 beta 標記

---

## 動手練習

1. 用 `web_search` 問今天的最新 AI 新聞
2. 用 `code_execution` 讓 Claude 計算費氏數列前 20 項，並畫成長條圖
3. 組合兩者：搜尋某個技術的最新版本號，再用程式碼展示如何使用
