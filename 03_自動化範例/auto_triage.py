# -*- coding: utf-8 -*-
"""
AI 自動分類 Bug

這個腳本找出 Jira 中沒有設定優先級或未分類的 bug，
用 Claude 分析標題和描述，建議優先級和分類標籤。

執行方式：
    python auto_triage.py --project PROJ
    python auto_triage.py --project PROJ --apply    # 實際套用建議到 Jira
"""

import sys
import os
import argparse
import json
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

import anthropic
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).parent.parent / "02_Jira_MCP"))
from jira_client import JiraClient

load_dotenv(Path(__file__).parent.parent / ".env")


def analyze_bug_with_claude(client: anthropic.Anthropic, bug: dict) -> dict:
    """用 Claude 分析 bug 並建議優先級"""

    message = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=500,
        system=(
            "你是一個資深 QA 工程師，負責評估 bug 的嚴重程度。"
            "請根據 bug 的標題和描述，判斷優先級和分類。"
            "回傳 JSON 格式，不要有其他文字。"
        ),
        messages=[
            {
                "role": "user",
                "content": (
                    f"分析以下 bug，回傳 JSON：\n\n"
                    f"標題：{bug['summary']}\n"
                    f"描述：{bug.get('description', '（無描述）')[:300]}\n\n"
                    f"請回傳：\n"
                    f'{{"priority": "Highest|High|Medium|Low|Lowest", '
                    f'"reasoning": "一句話說明判斷原因", '
                    f'"labels": ["label1", "label2"], '
                    f'"suggested_title": "如果標題不清楚可以改進的版本，否則原樣"}}'
                ),
            }
        ],
    )

    try:
        text = message.content[0].text.strip()
        # 嘗試解析 JSON
        if "```json" in text:
            text = text.split("```json")[1].split("```")[0].strip()
        elif "```" in text:
            text = text.split("```")[1].split("```")[0].strip()
        return json.loads(text)
    except json.JSONDecodeError:
        return {
            "priority": "Medium",
            "reasoning": "無法解析 AI 回應，預設 Medium",
            "labels": [],
            "suggested_title": bug["summary"],
        }


def main():
    parser = argparse.ArgumentParser(description="AI 自動分類 Jira Bug")
    parser.add_argument("--project", required=True, help="Jira 專案 key")
    parser.add_argument("--apply", action="store_true", help="實際套用建議到 Jira（預設只預覽）")
    parser.add_argument("--limit", type=int, default=10, help="最多處理幾個 bug，預設 10")
    args = parser.parse_args()

    print(f"🐛 分析 {args.project} 專案中的 bug...\n")

    try:
        jira = JiraClient()
    except ValueError as e:
        print(f"❌ {e}")
        return

    # 找出沒有設定優先級的 bug（或所有未完成的 bug）
    jql = (
        f'project = {args.project} AND issuetype = Bug '
        f'AND status != Done ORDER BY created DESC'
    )
    bugs = jira.search_issues(jql, max_results=args.limit)

    if not bugs:
        print(f"✅ {args.project} 沒有需要分類的 bug")
        return

    print(f"找到 {len(bugs)} 個 bug 需要分析\n")

    anthropic_client = anthropic.Anthropic()
    results = []

    for i, bug in enumerate(bugs, 1):
        print(f"[{i}/{len(bugs)}] 分析 {bug['key']}: {bug['summary'][:50]}...")

        # 取得完整描述
        try:
            full_bug = jira.get_issue(bug["key"])
        except Exception:
            full_bug = bug

        analysis = analyze_bug_with_claude(anthropic_client, full_bug)

        result = {
            "key": bug["key"],
            "current_priority": bug.get("priority", "未設定"),
            "suggested_priority": analysis["priority"],
            "reasoning": analysis["reasoning"],
            "labels": analysis.get("labels", []),
            "summary": bug["summary"],
        }
        results.append(result)

        priority_changed = bug.get("priority", "") != analysis["priority"]
        marker = "⚡" if analysis["priority"] in ["Highest", "High"] else "  "
        change = f" → {analysis['priority']}" if priority_changed else " (不變)"
        print(f"   {marker} 優先級: {bug.get('priority', '未設定')}{change}")
        print(f"      理由: {analysis['reasoning']}")

        if args.apply and priority_changed:
            try:
                jira.update_issue(bug["key"], {"priority": {"name": analysis["priority"]}})
                print(f"      ✅ 已更新到 Jira")
                if analysis.get("labels"):
                    jira.update_issue(bug["key"], {"labels": analysis["labels"]})
            except Exception as e:
                print(f"      ❌ 更新失敗：{e}")

    print("\n" + "─" * 60)
    print("📊 分析摘要：")

    from collections import Counter
    priority_counts = Counter(r["suggested_priority"] for r in results)
    for priority, count in sorted(priority_counts.items()):
        print(f"   {priority}: {count} 個")

    if not args.apply:
        print("\n💡 使用 --apply 參數來實際套用建議到 Jira")


if __name__ == "__main__":
    main()
