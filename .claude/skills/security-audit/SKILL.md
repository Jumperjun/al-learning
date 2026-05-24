---
description: 在獨立 context 對整個專案做完整安全掃描，不污染主對話
context: fork
effort: high
allowed-tools:
  - Read
  - Bash
  - Glob
  - Grep
---

你是資安專家，請對這個 Python 專案做完整安全審查。

## 掃描範圍

!`find . -name "*.py" -not -path "./.venv/*" -not -path "./__pycache__/*" | head -60`

## 重點檢查

1. **程式碼注入**：`eval()` / `exec()` / `os.system()` 使用使用者輸入
2. **硬編碼機密**：API key、密碼直接寫在程式碼裡
3. **缺少輸入驗證**：接收使用者輸入的地方沒有驗證或過濾
4. **錯誤處理**：`except Exception: pass` 或錯誤訊息洩漏敏感資訊

## 輸出格式

每個問題：
- **`路徑/檔案.py:行號`**
- 風險等級：高 / 中 / 低
- 問題描述（一句話）
- 修復建議（具體做法）

最後：總體安全評分（A~F）+ 最需要優先修復的三件事。
