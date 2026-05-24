# -*- coding: utf-8 -*-
"""
每日 Jira 活動報告

這個腳本查詢昨天在 Jira 中的所有活動，
用 Claude 生成一份可讀的中文摘要報告，儲存為 Markdown 檔案。

執行方式：
    python daily_report.py
    python daily_report.py --date 2025-01-15   # 指定日期
    python daily_report.py --project PROJ       # 指定專案
"""

import sys
import os
import argparse
from datetime import datetime, timedelta
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

import anthropic
from dotenv import load_dotenv

# 把上層目錄加入 path 才能 import jira_client
sys.path.insert(0, str(Path(__file__).parent.parent / "02_Jira_MCP"))
from jira_client import JiraClient

load_dotenv(Path(__file__).parent.parent / ".env")


def fetch_yesterday_activity(jira: JiraClient, date: str, project_key: str = None) -> dict:
    """取得指定日期的 Jira 活動"""
    date_obj = datetime.strptime(date, "%Y-%m-%d")
    next_day = (date_obj + timedelta(days=1)).strftime("%Y-%m-%d")

    base_jql = f'updated >= "{date}" AND updated < "{next_day}"'
    if project_key:
        base_jql = f'project = {project_key} AND {base_jql}'

    # 查詢更新的 issues
    updated = jira.search_issues(base_jql + " ORDER BY updated DESC", max_results=30)

    # 查詢新建立的 issues
    created_jql = f'created >= "{date}" AND created < "{next_day}"'
    if project_key:
        created_jql = f'project = {project_key} AND {created_jql}'
    created = jira.search_issues(created_jql + " ORDER BY created DESC", max_results=20)

    return {"date": date, "updated": updated, "created": created}


def generate_report_with_claude(activity: dict) -> str:
    """用 Claude 生成中文報告"""
    client = anthropic.Anthropic()

    activity_text = f"""
日期：{activity['date']}

新建立的 Issues（{len(activity['created'])} 個）：
{format_issues_for_prompt(activity['created'])}

更新的 Issues（{len(activity['updated'])} 個）：
{format_issues_for_prompt(activity['updated'])}
"""

    message = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=2000,
        system=(
            "你是一個技術 PM 助理，負責整理每日 Jira 工作報告。"
            "請用繁體中文、條理清晰的方式整理報告。"
            "格式要適合在 Slack 或 Email 中分享。"
        ),
        messages=[
            {
                "role": "user",
                "content": (
                    f"請根據以下 Jira 活動資料，生成一份每日工作摘要報告。\n\n"
                    f"{activity_text}\n\n"
                    "報告應包含：\n"
                    "1. 今日亮點（最重要的 2-3 件事）\n"
                    "2. 新增任務摘要\n"
                    "3. 進行中的重要更新\n"
                    "4. 需要注意的高優先級項目\n"
                    "5. 明日建議關注事項\n\n"
                    "如果沒有任何活動，請說明。"
                ),
            }
        ],
    )

    return message.content[0].text


def format_issues_for_prompt(issues: list) -> str:
    if not issues:
        return "（無）"
    lines = []
    for i in issues:
        lines.append(
            f"- [{i['key']}] {i['summary']} "
            f"[狀態: {i['status']}, 優先級: {i.get('priority', '-')}, "
            f"指派: {i['assignee']}]"
        )
    return "\n".join(lines)


def save_report(report: str, date: str, output_dir: Path):
    output_dir.mkdir(exist_ok=True)
    filename = output_dir / f"daily_report_{date}.md"

    header = f"# Jira 每日報告 - {date}\n\n"
    header += f"*生成時間：{datetime.now().strftime('%Y-%m-%d %H:%M')}*\n\n"
    header += "---\n\n"

    filename.write_text(header + report, encoding="utf-8")
    return filename


def main():
    parser = argparse.ArgumentParser(description="Jira 每日活動報告生成器")
    parser.add_argument("--date", default=None, help="日期（YYYY-MM-DD），預設為昨天")
    parser.add_argument("--project", default=None, help="限定專案 key（選填）")
    parser.add_argument("--output", default="reports", help="輸出目錄，預設 reports/")
    args = parser.parse_args()

    if args.date:
        date = args.date
    else:
        date = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")

    print(f"📅 生成 {date} 的 Jira 活動報告...")

    try:
        jira = JiraClient()
    except ValueError as e:
        print(f"❌ {e}")
        return

    print("🔍 查詢 Jira 活動...")
    activity = fetch_yesterday_activity(jira, date, args.project)
    print(f"   找到 {len(activity['created'])} 個新 issue，{len(activity['updated'])} 個更新")

    if not activity["created"] and not activity["updated"]:
        print("ℹ️  這天沒有任何 Jira 活動")
        return

    print("🤖 用 Claude 生成報告...")
    report = generate_report_with_claude(activity)

    output_dir = Path(__file__).parent / args.output
    saved_path = save_report(report, date, output_dir)
    print(f"\n✅ 報告已儲存：{saved_path}")
    print("\n" + "─" * 50)
    print(report)


if __name__ == "__main__":
    main()
