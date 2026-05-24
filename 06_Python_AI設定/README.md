# 06 Python AI 設定

學習在 Python 程式裡呼叫 Claude API 時，各種參數如何影響輸出品質、速度與成本。

---

## 這個資料夾的範圍

「**設定 API 呼叫怎麼跑**」— 跟 Claude Code 工具設定無關。

| 檔案 | 內容 |
|------|------|
| `Python_AI參數.md` | 四個核心參數的原理與使用時機 |
| `demo_ai_settings.py` | 互動式示範，跑起來看實際差異 |

> **Claude Code 工具設定**（settings.json、permissions、hooks）→ 見 [`05_ClaudeCode設定/`](../05_ClaudeCode設定/README.md)

---

## 四個核心參數

| 參數 | 一句話 | 何時用 |
|------|--------|--------|
| `temperature` | 控制輸出隨機性 | 程式碼用 0，創意寫作用 0.7+ |
| `cache_control` | 快取 system prompt，省 90% 成本 | 重複使用同一個長 prompt |
| `stream()` | 邊生成邊顯示 | 任何需要即時回應的 UI |
| `thinking` | 讓 Claude 先「想」再回答 | 複雜決策、架構設計 |

---

## 快速開始

```bash
# 跑全部示範（互動式選單）
python demo_ai_settings.py

# 跑單一示範
python demo_ai_settings.py --demo temperature
python demo_ai_settings.py --demo caching
python demo_ai_settings.py --demo streaming
python demo_ai_settings.py --demo thinking
```

需要先設定 `ANTHROPIC_API_KEY`（放在 `.env` 或環境變數）。
