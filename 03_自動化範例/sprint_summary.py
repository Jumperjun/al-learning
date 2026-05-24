# -*- coding: utf-8 -*-
"""
Sprint 週報生成器

自動分析目前 active sprint 的狀態，
用 Claude 生成一份適合在 sprint review 前分享的週報。

執行方式：
    python sprint_summary.py --board-id 1
    python sprint_summary.py --board-id 1 --output report.md
"""

import sys
import os
import argparse
from datetime import datetime
from pathlib import Path
from collections import Counter

sys.stdout.reconfigure(encoding="utf-8")

import anthropic
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).parent.parent / "02_Jira_MCP"))
from jira_client import JiraClient

load_dotenv(Path(__file__).parent.parent / ".env")


def calculate_sprint_stats(issues: list) -> dict:
    """計算 sprint 統計數字"""
    status_counts = Counter(i["status"] for i in issues)
    type_counts = Counter(i.get("type", "Task") for i in issues)
    assignee_counts = Counter(i["assignee"] for i in issues)

    done_statuses = {"Done", "Closed", "Resolved", "完成"}
    in_progress_statuses = {"In Progress", "進行中", "In Review", "Testing"}

    done = sum(v for k, v in status_counts.items() if k in done_statuses)
    in_progress = sum(v for k, v in status_counts.items() if k in in_progress_statuses)
    todo = len(issues) - done - in_progress

    return {
        "total": len(issues),
        "done": done,
        "in_progress": in_progress,
        "todo": todo,
        "completion_rate": round(done / len(issues) * 100) if issues else 0,
        "status_breakdown": dict(status_counts),
        "type_breakdown": dict(type_counts),
        "top_assignees": assignee_counts.most_common(5),
    }


def generate_sprint_report(
    client: anthropic.Anthropic,
    sprint_info: dict,
    issues: list,
    stats: dict,
) -> str:
    issues_text = "\n".join(
        f"- [{i['key']}] {i['summary']} [狀態: {i['status']}, 指派: {i['assignee']}]"
        for i in issues
    )

    stats_text = f"""
Sprint: {sprint_info.get('name', 'Active Sprint')}
期間: {sprint_info.get('start_date', '-')} ~ {sprint_info.get('end_date', '-')}

統計：
- 總計: {stats['total']} 個 issues
- 已完成: {stats['done']} 個 ({stats['completion_rate']}%)
- 進行中: {stats['in_progress']} 個
- 待開始: {stats['todo']} 個

狀態分布: {stats['status_breakdown']}
類型分布: {stats['type_breakdown']}
"""

    message = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=2500,
        system=(
            "你是一個技術 PM，負責撰寫 sprint 週報。"
            "請用繁體中文，格式清晰，適合在 sprint review 前分享給團隊和 stakeholders。"
        ),
        messages=[
            {
                "role": "user",
                "content": (
                    f"請根據以下資料生成 Sprint 週報：\n\n"
                    f"統計資料：\n{stats_text}\n\n"
                    f"所有 Issues：\n{issues_text}\n\n"
                    "報告格式：\n"
                    "# Sprint 週報\n\n"
                    "## 執行摘要（2-3 句話）\n\n"
                    "## Sprint 目標完成度\n"
                    "（說明完成率，哪些完成了，哪些還沒）\n\n"
                    "## 本週亮點\n"
                    "（最重要的 3-5 項完成事項）\n\n"
                    "## 進行中的工作\n"
                    "（目前在做的重要項目）\n\n"
                    "## 風險與阻礙\n"
                    "（根據未完成項目推測可能的風險）\n\n"
                    "## 下週計畫\n"
                    "（建議下個 sprint 優先處理的事項）\n\n"
                    "## 數字總覽\n"
                    "（表格呈現完成率等統計）"
                ),
            }
        ],
    )

    return message.content[0].text


def main():
    parser = argparse.ArgumentParser(description="Sprint 週報生成器")
    parser.add_argument("--board-id", type=int, required=True, help="Jira Board ID")
    parser.add_argument("--output", default=None, help="輸出檔案路徑（選填）")
    args = parser.parse_args()

    print(f"📊 生成 Board {args.board_id} 的 Sprint 週報...\n")

    try:
        jira = JiraClient()
    except ValueError as e:
        print(f"❌ {e}")
        return

    # 取得 active sprint
    print("🔍 取得 active sprint...")
    sprints = jira.list_sprints(args.board_id, state="active")

    if not sprints or "error" in sprints[0]:
        print(f"❌ 找不到 active sprint：{sprints}")
        return

    sprint = sprints[0]
    print(f"   Sprint: {sprint['name']} ({sprint['start_date']} ~ {sprint['end_date']})")

    # 取得 sprint 中的所有 issues
    print("📋 取得 sprint issues...")
    issues = jira.get_sprint_issues(sprint["id"])
    print(f"   共 {len(issues)} 個 issues")

    if not issues:
        print("ℹ️  這個 sprint 沒有 issues")
        return

    stats = calculate_sprint_stats(issues)
    print(f"\n   完成率：{stats['completion_rate']}% ({stats['done']}/{stats['total']})")

    print("\n🤖 用 Claude 生成週報...")
    anthropic_client = anthropic.Anthropic()
    report = generate_sprint_report(anthropic_client, sprint, issues, stats)

    # 決定輸出位置
    if args.output:
        output_path = Path(args.output)
    else:
        output_path = Path(__file__).parent / f"sprint_summary_{datetime.now().strftime('%Y%m%d')}.md"

    output_path.write_text(report, encoding="utf-8")
    print(f"\n✅ 週報已儲存：{output_path}")
    print("\n" + "─" * 60)
    print(report)


if __name__ == "__main__":
    main()
