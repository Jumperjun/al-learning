# CLAUDE.md — al-learning 專案指引

## 專案目標

這是一個 AI 技術學習專案，目標是：
1. 理解並實作 MCP（Model Context Protocol）
2. 透過 MCP 串接 Jira，實現 AI 驅動的專案管理自動化
3. 學習 AI 應用的資安防禦技術
4. 掌握 Claude Code 設定（settings、permissions、hooks）與 Python AI 參數
5. 深入 Claude API 進階功能：Tool Use、Vision、Batch、Files API、Server 工具
6. 建立能自主規劃執行的 AI 代理人（Agent Loop）

## 目錄結構與用途

```
al-learning/
├── 01_MCP基礎/
│   ├── 如何寫一個MCP.md         ← 步驟教學（新手從這裡看）
│   ├── concepts.md              ← MCP 協議底層原理
│   └── hello_mcp/
│       ├── server.py            ← 示範 MCP server（3 個教學工具）
│       └── test_client.py       ← 直接呼叫工具，印出 JSON-RPC 訊息
│
├── 02_Jira_MCP/
│   ├── server.py                ← 主要 MCP server（8 個 Jira 工具）
│   ├── jira_client.py           ← Jira REST API v3 封裝層
│   └── test_connection.py       ← 驗證 Jira 連線設定
│
├── 03_自動化範例/
│   ├── daily_report.py          ← 每日 Jira 活動摘要 → Markdown 報告
│   ├── auto_triage.py           ← AI 分析 bug 優先級（支援 --apply 直接更新）
│   └── sprint_summary.py        ← Active sprint 週報生成器
│
├── 04_資安應用/
│   ├── concepts.md              ← Prompt Injection、OWASP LLM Top 10
│   ├── code_scanner.py          ← 用 Claude 掃描程式碼漏洞
│   ├── prompt_guard.py          ← 規則式 + AI 雙層 Prompt Injection 偵測
│   └── secret_scanner.py        ← 硬編碼機密掃描（不需 API）
│
├── 05_ClaudeCode設定/            ← 設定「工具」怎麼跑
│   ├── settings與permissions.md ← 4 層 scope、所有設定欄位、permissions 語法
│   └── Hooks教學.md              ← 26 個事件、5 種 handler、JSON stdin/stdout
│
├── 06_Python_AI設定/             ← 設定「API 呼叫」怎麼跑
│   ├── Python_AI參數.md          ← temperature、caching、streaming、thinking 原理
│   └── demo_ai_settings.py      ← 互動式示範（跑起來看差異）
│
├── 07_Skill教學/                 ← 撰寫自訂斜線指令
│   ├── 教學：從零學會寫SKILL.md  ← 完整教學（4 種類型 + 所有語法）
│   ├── 範例/01_基礎型.md         ← $ARGUMENTS 基礎用法
│   ├── 範例/02_動態注入.md       ← !`command` 自動帶入 context
│   ├── 範例/03_純Shell執行.md    ← disable-model-invocation 純 shell
│   ├── 範例/04_子代理人.md       ← context: fork 獨立對話
│   └── 練習題目.md               ← 3 個動手練習 + 參考答案
│
├── 08_Tool_Use/                  ← Tool Use / Function Calling
│   ├── Tool_Use教學.md           ← 工具定義、agentic loop、tool_choice
│   └── demo_tool_use.py          ← 計算機、天氣、多工具示範
│
├── 09_Vision/                    ← 圖片分析
│   ├── Vision教學.md             ← base64/URL 傳圖、多圖、尺寸限制
│   └── demo_vision.py            ← 從檔案或 URL 分析圖片
│
├── 10_Batch_API/                 ← 非同步批次處理（省 50% 費用）
│   ├── Batch_API教學.md          ← 建立批次、輪詢狀態、讀取 JSONL 結果
│   └── demo_batch.py             ← 情感分析 + 摘要批次示範
│
├── 11_Files_API/                 ← 上傳一次、多次引用
│   ├── Files_API教學.md          ← upload/list/delete、file_id 引用方式
│   └── demo_files.py             ← 上傳文字檔、查詢三次、刪除
│
├── 12_Server工具/                ← web_search、code_execution（Anthropic 代管）
│   ├── Server工具教學.md         ← 三個內建工具、費用說明、沙盒限制
│   └── demo_server_tools.py      ← 搜尋、程式執行、組合示範
│
├── 13_Computer_Use/              ← 桌面自動化（需隔離環境）
│   ├── Computer_Use教學.md       ← 15 種動作、完整 loop、安全注意事項
│   └── demo_computer_use.py      ← 模擬模式（不實際控制電腦）
│
├── 14_Agent_Loop/                ← ReAct 代理人（整合所有技術）
│   ├── Agent_Loop教學.md         ← ReAct 模式、狀態管理、安全限制
│   └── demo_research_agent.py    ← 研究助理：自主搜尋 + 儲存 + 報告
│
├── 15_Memory系統/                ← 跨 session 記憶機制
│   ├── Memory系統教學.md         ← CLAUDE.md、rules/、Auto Memory、CLAUDE.local.md
│   └── README.md
│
├── 16_Subagents/                 ← 子代理人（獨立 context 的專門 AI）
│   ├── Subagents教學.md          ← 內建 agent、自訂 agent、費用控制
│   ├── README.md
│   └── 範例/
│       ├── react-reviewer.md     ← React/TypeScript code reviewer（haiku）
│       └── java-reviewer.md      ← Java Spring Boot reviewer（sonnet）
│
├── .claude/
│   ├── settings.local.json      ← 本專案的設定（model、permissions、hooks、MCP）
│   ├── hooks/                   ← Hook 腳本（Python，JSON stdin/stdout）
│   │   ├── log_tool_use.py      ← PostToolUse：記錄工具呼叫
│   │   ├── log_jira_write.py    ← PreToolUse：記錄 Jira 寫入
│   │   └── log_session_end.py   ← Stop：加分隔線
│   ├── commands/                ← 舊格式 Skill
│   │   ├── new-mcp-tool.md      ← /new-mcp-tool
│   │   ├── explain-mcp.md       ← /explain-mcp
│   │   ├── jira-query.md        ← /jira-query
│   │   ├── security-check.md    ← /security-check
│   │   └── harness-help.md      ← /harness-help
│   └── skills/                  ← 新格式 Skill（示範用）
│       ├── summarize-file/      ← /summarize-file <路徑>
│       ├── review-changes/      ← /review-changes（自動讀 git diff）
│       ├── run-tests/           ← /run-tests（純 shell，零 token）
│       └── security-audit/      ← /security-audit（fork 子代理人）
│
├── .env                         ← 金鑰（不 commit）
├── .env.example                 ← 金鑰範本
└── SECURITY.md                  ← 已修復漏洞記錄和資安守則
```


## 環境變數

| 變數 | 必填 | 說明 |
|------|------|------|
| `ANTHROPIC_API_KEY` | ✅ | Claude API 金鑰 |
| `JIRA_URL` | Jira 功能 | 例如 `https://yourco.atlassian.net` |
| `JIRA_EMAIL` | Jira 功能 | Atlassian 帳號 email |
| `JIRA_API_TOKEN` | Jira 功能 | 從 id.atlassian.com 產生 |

## MCP Server 架構說明

### 02_Jira_MCP/server.py — 工具清單

| 工具名稱 | 用途 | 需要的參數 |
|---------|------|-----------|
| `list_projects` | 列出所有 Jira 專案 | 無 |
| `get_issue` | 取得 issue 詳情 | `issue_key` (格式: PROJ-123) |
| `search_issues` | JQL 查詢 | `jql`, `max_results` (上限50) |
| `create_issue` | 建立新 issue | `project_key`, `summary`, 其他選填 |
| `update_issue` | 更新 issue 欄位 | `issue_key`, 欲更新的欄位 |
| `add_comment` | 新增留言 | `issue_key`, `comment` |
| `list_boards` | 列出看板 | `project_key` (選填) |
| `list_sprints` | 列出 sprints | `board_id`, `state` |
| `get_sprint_issues` | Sprint 的所有 issues | `sprint_id` |

### 輸入驗證規則（已實作）
- `issue_key`：必須符合 `^[A-Z][A-Z0-9_]{0,9}-\d{1,6}$`（如 PROJ-123）
- `project_key`：必須符合 `^[A-Z][A-Z0-9_]{0,9}$`（如 PROJ）
- `max_results`：強制上限 50

## 程式碼規範

### Python 慣例
- 所有檔案開頭：`# -*- coding: utf-8 -*-`
- 所有 open() 指定 `encoding="utf-8"`
- 互動式腳本開頭：`sys.stdout.reconfigure(encoding="utf-8")`
- 路徑操作用 `pathlib.Path`，不用字串拼接

### MCP Server 規範
- 每個工具的 `description` 必須包含：**做什麼** + **何時呼叫的觸發條件**
- 工具執行包在 `try/except Exception` 中，錯誤以 `TextContent` 回傳，不讓 server crash
- 使用者輸入的 key 一律先通過驗證函數

### 安全規範
- 不用 `eval()`：計算式改用 AST 安全解析器（見 `hello_mcp/server.py`）
- 使用者輸入不直接嵌入 prompt：用 `<user_data>` XML 標籤隔離
- 機密只存 `.env`，用 `os.getenv()` 讀取

## 可用的 Slash 指令（Skills）

在此專案執行 `claude` 後，可使用：

| 指令 | 功能 | 範例 |
|------|------|------|
| `/new-mcp-tool` | 新增 Jira MCP 工具 | `/new-mcp-tool 新增一個查詢 issue 歷程的工具` |
| `/explain-mcp` | 解釋 MCP 概念 | `/explain-mcp inputSchema 是什麼` |
| `/jira-query` | 自然語言轉 JQL | `/jira-query 找出本週建立的高優先級 bug` |
| `/security-check` | 程式碼資安審查 | `/security-check 02_Jira_MCP/server.py` |
| `/harness-help` | 解答 Settings/Hooks 問題 | `/harness-help 怎麼寫 PreToolUse hook` |
| `/summarize-file` | 摘要任意檔案 | `/summarize-file 02_Jira_MCP/server.py` |
| `/review-changes` | 對 git diff 做 code review | `/review-changes` |
| `/run-tests` | 直接執行 pytest | `/run-tests` |
| `/security-audit` | 完整安全掃描（fork） | `/security-audit` |

## Claude Code 設定說明（.claude/settings.local.json）

### Permissions
- **自動允許**：`Read`、git 唯讀指令、pip 查詢
- **永久阻擋**：`rm -rf*`、`git push --force*`、`git reset --hard*`

### Hooks
Hook 腳本放在 `.claude/hooks/`，透過 JSON stdin/stdout 與 Claude Code 溝通。

| 事件 | 腳本 | 動作 |
|------|------|------|
| `PostToolUse` | `log_tool_use.py` | 記錄工具呼叫到 `session_log.txt` |
| `PreToolUse` | `log_jira_write.py` | Jira 寫入前記錄到 `jira_write_log.txt` |
| `Stop` | `log_session_end.py` | 加分隔線 |

詳細說明見 `05_ClaudeCode設定/Hooks教學.md`。

## 學習路徑（給使用者）

```
── 第一階段：MCP 基礎 ──
1.  讀 01_MCP基礎/如何寫一個MCP.md
2.  執行 python 01_MCP基礎/hello_mcp/test_client.py
3.  讀 01_MCP基礎/concepts.md
4.  填 .env，執行 python 02_Jira_MCP/test_connection.py
5.  在根目錄執行 claude，說「列出我的 Jira 專案」

── 第二階段：Claude Code 工具設定 ──
6.  讀 15_Memory系統/Memory系統教學.md   ← 先建好 CLAUDE.md 和 .claude/rules/，後面全受益
7.  讀 05_ClaudeCode設定/settings與permissions.md
8.  讀 05_ClaudeCode設定/Hooks教學.md
9.  執行 python 06_Python_AI設定/demo_ai_settings.py

── 第三階段：資安 + Skill ──
10. 讀 04_資安應用/concepts.md，執行 prompt_guard.py --demo
11. 讀 07_Skill教學/教學：從零學會寫SKILL.md
12. 試用 /summarize-file、/review-changes、/run-tests、/security-audit
13. 完成 07_Skill教學/練習題目.md 的 3 個練習

── 第四階段：Claude API 進階功能 ──
14. 讀 08_Tool_Use/Tool_Use教學.md，執行 demo_tool_use.py
15. 讀 09_Vision/Vision教學.md，執行 demo_vision.py
16. 讀 10_Batch_API/Batch_API教學.md，執行 demo_batch.py
17. 讀 11_Files_API/Files_API教學.md，執行 demo_files.py
18. 讀 12_Server工具/Server工具教學.md，執行 demo_server_tools.py

── 第五階段：自主代理人 ──
19. 讀 13_Computer_Use/Computer_Use教學.md，執行 demo_computer_use.py --demo simulate
20. 讀 14_Agent_Loop/Agent_Loop教學.md，執行 demo_research_agent.py --topic "Python asyncio"
21. 讀 16_Subagents/Subagents教學.md，用 /agents 建立 react-reviewer 或 java-reviewer
22. 把 16_Subagents/範例/ 的 .md 複製進自己專案的 .claude/agents/ 直接使用
23. 用 /new-mcp-tool 新增自己的工具
```

## 注意事項

- `03_自動化範例/auto_triage.py --apply` 會**實際修改 Jira**，謹慎使用
- MCP server 僅應透過 stdio 在本地使用，不要暴露到網路
- `.env` 不能 commit，`git status` 前先確認
