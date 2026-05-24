# 資安說明

## 已知並修復的安全問題

| 問題 | 嚴重性 | 位置 | 修復方式 |
|------|--------|------|---------|
| `eval()` 執行使用者輸入 | HIGH | `01_MCP基礎/hello_mcp/server.py` | 換成 AST 安全解析器，只允許數學運算 |
| Issue key 無驗證（注入風險）| MEDIUM | `02_Jira_MCP/server.py` | 加上 regex 白名單（`[A-Z]+-\d+` 格式） |
| max_results 無上限 | LOW | `02_Jira_MCP/server.py` | 限制最大 50 筆，防止資源濫用 |

## 使用這個專案的安全守則

### API 金鑰管理
- **永遠不要** commit `.env` 檔案（`.gitignore` 已設定）
- 使用 `.env.example` 作為範本，**不填入真實值**
- 如果不小心 commit 了金鑰，立即撤銷並重新產生

### MCP Server 安全
- MCP server 只應在本地執行（stdio transport），不要暴露到網路
- 每個工具只給最小所需的權限
- 使用者輸入在傳給 API 前必須驗證格式

### Jira 自動化安全
- `auto_triage.py --apply` 會直接修改 Jira，執行前確認有備份或可回復
- Jira comment 和 issue 描述可能含有惡意 prompt（Indirect Injection），AI 讀取時要注意
- 不要把 Jira API token 寫入 issue 或 comment

### Prompt Injection 防禦
詳見 `04_資安應用/concepts.md` 和 `04_資安應用/prompt_guard.py`。

## 資安工具使用方式

### 掃描整個專案的機密洩露
```bash
python 04_資安應用/secret_scanner.py --dir .
```

### 掃描程式碼漏洞
```bash
python 04_資安應用/code_scanner.py --dir . --exclude __pycache__ .venv
```

### 測試 Prompt Injection 防禦
```bash
python 04_資安應用/prompt_guard.py --demo
```

## 回報安全問題

這是個人學習專案。如果發現安全問題，直接修改程式碼即可。
