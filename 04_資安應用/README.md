# 04 資安應用

學習如何用 AI 處理資安問題，以及如何保護 AI 應用本身。

## 學習內容

| 檔案 | 學什麼 |
|------|--------|
| `concepts.md` | Prompt Injection、OWASP LLM Top 10、AI 應用資安概念 |
| `code_scanner.py` | 用 Claude 掃描程式碼的 OWASP 漏洞 |
| `prompt_guard.py` | 偵測並防禦 Prompt Injection 攻擊 |
| `secret_scanner.py` | 掃描硬編碼的 API Key、密碼 |

## 快速開始

```bash
# 1. 先讀概念
# 開啟 concepts.md

# 2. 掃描整個專案的機密洩露（不需要 API）
python secret_scanner.py --dir ..

# 3. 示範 Prompt Injection 攻擊和防禦
python prompt_guard.py --demo

# 4. 掃描程式碼漏洞（需要 Anthropic API）
python code_scanner.py --file ../01_MCP基礎/hello_mcp/server.py
```

## 這個模組修復了什麼

這個模組加入時，同時修復了專案中的兩個安全問題：

1. **`01_MCP基礎/hello_mcp/server.py`** — `eval()` 換成 AST 安全解析器
2. **`02_Jira_MCP/server.py`** — issue key 和 project key 加上格式驗證

## 延伸學習

- [OWASP Top 10 for LLM Applications](https://owasp.org/www-project-top-10-for-large-language-model-applications/)
- [Anthropic 安全文件](https://docs.anthropic.com/en/docs/test-and-evaluate/strengthen-guardrails/reduce-prompt-injections)
- [PortSwigger Web Security Academy](https://portswigger.net/web-security)（一般 Web 資安）
