# 12 Server-side Tools（Anthropic 代管工具）

不需要自己實作工具邏輯——直接用 Anthropic 幫你跑的內建工具。

---

## 這個資料夾的範圍

「**讓 Claude 搜尋網路、執行 Python 程式、抓取網頁——全由 Anthropic 負責執行**」

| 工具 | 說明 |
|------|------|
| `web_search` | 即時搜尋網路，取得最新資訊 |
| `code_execution` | 在沙盒 Python 環境執行程式碼 |
| `web_fetch` | 抓取指定 URL 的網頁內容 |

| 檔案 | 內容 |
|------|------|
| `Server工具教學.md` | 三種工具的用法和注意事項 |
| `demo_server_tools.py` | 搜尋、計算、抓網頁示範 |

---

## 和 Tool Use（自定義工具）的差別

| | Server-side Tools | 自定義 Tool Use |
|-|-------------------|----------------|
| **誰執行** | Anthropic 的伺服器 | 你自己的程式 |
| **需要實作** | 不需要 | 需要寫邏輯 |
| **適合** | 搜尋、計算、抓網頁 | 你的 API、資料庫 |

---

## 快速開始

```bash
python demo_server_tools.py --demo search
python demo_server_tools.py --demo code
python demo_server_tools.py --demo fetch
```
