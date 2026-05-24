---
description: 在 02_Jira_MCP/server.py 新增一個 MCP 工具，自動產生 Tool 定義和 call_tool 處理邏輯
---

# 新增 MCP 工具

請幫我在 `02_Jira_MCP/server.py` 新增一個 MCP 工具。

## 工具需求

$ARGUMENTS

## 你需要做的事

1. **讀取** `02_Jira_MCP/server.py` 和 `02_Jira_MCP/jira_client.py` 了解現有架構
2. **在 `list_tools()`** 的回傳清單中加入新的 `types.Tool(...)` 定義，包含：
   - `name`：英文小寫加底線
   - `description`：說明工具用途 + 何時應該呼叫（讓 Claude 知道觸發時機）
   - `inputSchema`：完整的 JSON Schema 參數定義
3. **在 `call_tool()`** 加入對應的 `elif name == "..."` 分支處理邏輯
4. **如果需要新的 Jira API**，在 `jira_client.py` 加入對應方法
5. **更新 `02_Jira_MCP/README.md`** 的工具列表

## 程式碼規範

- 所有工具執行包在 `try/except Exception` 中，錯誤用 `TextContent` 回傳
- 輸入驗證：issue key 用 `_validate_issue_key()`，project key 用 `_validate_project_key()`
- description 必須包含「當使用者...時使用」的觸發條件
- 回傳格式用 `_format_json()` 或自訂格式化函數，不要直接 str()

## 完成後

告訴我：
- 新增了哪個工具（name）
- description 是什麼
- 如何測試：提供一個可以對 Claude 說的測試語句
