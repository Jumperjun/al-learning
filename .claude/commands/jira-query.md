---
description: 幫我把自然語言查詢需求轉換成 JQL，並透過 Jira MCP 執行
---

# Jira 查詢助手

我想查詢：$ARGUMENTS

## 請做以下事情

1. **將需求轉成 JQL** 並說明 JQL 語法的意思
2. **呼叫 `search_issues` 工具**執行查詢
3. **整理結果**，以清楚的格式顯示（表格或條列）
4. **如果結果太多**，建議更精確的過濾條件

## JQL 常用語法參考

```
# 時間
created >= startOfDay()
updated >= startOfWeek()
created >= "2025-01-01"

# 狀態
status = "In Progress"
status not in (Done, Closed)
status changed to "In Progress" after startOfWeek()

# 指派
assignee = currentUser()
assignee is EMPTY

# Sprint
sprint in openSprints()
sprint = "Sprint 23"

# 優先級和類型
priority in (High, Highest)
issuetype = Bug
issuetype in (Bug, Task)

# 標籤和組合
labels = "frontend"
project = PROJ AND issuetype = Bug AND priority = High
```
