---
description: 對指定的程式碼或檔案做資安審查，找出 OWASP 漏洞、Prompt Injection 風險、機密洩露
---

# 資安審查

$ARGUMENTS

## 審查範圍

請依序檢查：

### 1. 程式碼漏洞（OWASP Top 10）
- `eval()` / `exec()` 執行使用者輸入
- SQL / 命令 / Path injection
- 不安全的反序列化
- 輸入未驗證就傳給外部 API
- `requests` 呼叫有 `verify=False`

### 2. AI 特有的資安風險
- Prompt Injection 風險：使用者輸入是否直接嵌入 prompt？
- 是否有適當的輸入隔離（`<user_data>` 標籤等）？
- AI 輸出是否未經驗證就直接執行？
- 工具是否有最小權限設計？

### 3. 機密資料
- 硬編碼的 API Key、密碼、token
- 環境變數是否正確使用 `os.getenv()`

## 回報格式

對每個問題：
- **嚴重性**：CRITICAL / HIGH / MEDIUM / LOW
- **位置**：檔案:行號
- **問題說明**：一句話
- **修復建議**：具體的程式碼修改

如果沒有問題，說明已檢查的內容並確認安全。
