# Jira 自動化範例

這裡有三個實用腳本，直接用 Claude API + Jira API，不需要 MCP。
適合排程執行或一次性任務。

## 腳本說明

| 腳本 | 功能 | 適合何時用 |
|------|------|-----------|
| `daily_report.py` | 摘要昨天的 Jira 活動 | 每天早上自動執行 |
| `auto_triage.py` | AI 分析新 bug 並建議優先級 | bug 進來時執行 |
| `sprint_summary.py` | 生成 sprint 週報 | sprint review 前 |

## 執行方式

### 每日報告
```bash
python daily_report.py
# 輸出：daily_report_YYYY-MM-DD.md
```

### 自動分類 Bug
```bash
python auto_triage.py --project PROJ
# 分析指定專案中所有未分類的 bug
```

### Sprint 週報
```bash
python sprint_summary.py --board-id 1
# 分析 active sprint，輸出 sprint_summary.md
```

## 排程執行（Windows Task Scheduler）

```powershell
# 每天早上 9:00 執行每日報告
$action = New-ScheduledTaskAction -Execute "python" -Argument "D:\郡郡學程式\side-project\al-learning\03_自動化範例\daily_report.py"
$trigger = New-ScheduledTaskTrigger -Daily -At "09:00"
Register-ScheduledTask -TaskName "JiraDailyReport" -Action $action -Trigger $trigger
```
