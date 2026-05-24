# -*- coding: utf-8 -*-
"""
Jira MCP Server

讓 Claude 能夠直接操作 Jira 的 MCP 伺服器。
包含 issues 查詢/建立/更新、sprint 管理、留言等工具。

執行方式（測試）：
    python server.py

透過 Claude Code 使用：
    在專案根目錄執行 claude（已設定在 .claude/settings.local.json）
"""

import sys
import asyncio
import json
import re

sys.stdout.reconfigure(encoding="utf-8")

_ISSUE_KEY_RE = re.compile(r"^[A-Z][A-Z0-9_]{0,9}-\d{1,6}$")
_PROJECT_KEY_RE = re.compile(r"^[A-Z][A-Z0-9_]{0,9}$")


def _validate_issue_key(key: str) -> str:
    """防止 JQL injection：issue key 必須符合 PROJ-123 格式。"""
    if not _ISSUE_KEY_RE.match(key):
        raise ValueError(f"無效的 issue key：{key!r}（格式應為 PROJ-123）")
    return key


def _validate_project_key(key: str) -> str:
    if not _PROJECT_KEY_RE.match(key):
        raise ValueError(f"無效的 project key：{key!r}")
    return key

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp import types

from jira_client import JiraClient

app = Server("jira-mcp")

# Lazy init：第一次工具呼叫才連線，避免 server 啟動時就要求金鑰
_jira: JiraClient | None = None


def get_jira() -> JiraClient:
    global _jira
    if _jira is None:
        _jira = JiraClient()
    return _jira


# ── 工具宣告 ────────────────────────────────────────────────────────────────────
@app.list_tools()
async def list_tools() -> list[types.Tool]:
    return [
        types.Tool(
            name="list_projects",
            description=(
                "列出 Jira 中所有的專案。當使用者問「有哪些專案」、"
                "「列出 Jira 專案」或需要知道專案 key 時使用。"
            ),
            inputSchema={"type": "object", "properties": {}, "required": []},
        ),
        types.Tool(
            name="get_issue",
            description=(
                "取得指定 Jira issue 的完整資訊，包含標題、狀態、優先級、"
                "指派人、描述。當使用者提到 issue key（例如 PROJ-123）時使用。"
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "issue_key": {
                        "type": "string",
                        "description": "Issue key，例如 PROJ-123 或 DEV-456",
                    }
                },
                "required": ["issue_key"],
            },
        ),
        types.Tool(
            name="search_issues",
            description=(
                "用 JQL（Jira Query Language）搜尋 issues。"
                "當使用者要查詢多個 issues，例如「我的 tickets」、"
                "「未完成的 bug」、「本週建立的任務」時使用。"
                "Claude 會根據使用者的自然語言自動產生 JQL。"
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "jql": {
                        "type": "string",
                        "description": (
                            "JQL 查詢字串，例如：\n"
                            "- assignee = currentUser() AND status != Done\n"
                            "- project = PROJ AND issuetype = Bug AND priority = High\n"
                            "- created >= startOfWeek() ORDER BY created DESC"
                        ),
                    },
                    "max_results": {
                        "type": "integer",
                        "description": "最多回傳幾筆，預設 20，最多 50",
                        "default": 20,
                    },
                },
                "required": ["jql"],
            },
        ),
        types.Tool(
            name="create_issue",
            description=(
                "在 Jira 建立新的 issue（任務、bug、故事等）。"
                "當使用者說「建立」、「新增」、「回報一個 bug」時使用。"
                "必須知道專案 key，若不知道先呼叫 list_projects。"
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "project_key": {"type": "string", "description": "專案 key，例如 PROJ"},
                    "summary": {"type": "string", "description": "Issue 標題"},
                    "issue_type": {
                        "type": "string",
                        "enum": ["Task", "Bug", "Story", "Epic", "Sub-task"],
                        "description": "Issue 類型，預設 Task",
                        "default": "Task",
                    },
                    "description": {"type": "string", "description": "詳細描述（選填）"},
                    "priority": {
                        "type": "string",
                        "enum": ["Highest", "High", "Medium", "Low", "Lowest"],
                        "description": "優先級，預設 Medium",
                        "default": "Medium",
                    },
                    "labels": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "標籤列表（選填），例如 [\"frontend\", \"urgent\"]",
                    },
                },
                "required": ["project_key", "summary"],
            },
        ),
        types.Tool(
            name="update_issue",
            description=(
                "更新現有 issue 的欄位，例如改標題、優先級、狀態。"
                "當使用者要修改 issue 內容時使用。"
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "issue_key": {"type": "string", "description": "Issue key，例如 PROJ-123"},
                    "summary": {"type": "string", "description": "新標題（選填）"},
                    "priority": {
                        "type": "string",
                        "enum": ["Highest", "High", "Medium", "Low", "Lowest"],
                        "description": "新優先級（選填）",
                    },
                    "description": {"type": "string", "description": "新描述（選填）"},
                },
                "required": ["issue_key"],
            },
        ),
        types.Tool(
            name="add_comment",
            description=(
                "在 Jira issue 新增留言。"
                "當使用者要在 issue 留言、更新進度、記錄資訊時使用。"
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "issue_key": {"type": "string", "description": "Issue key"},
                    "comment": {"type": "string", "description": "留言內容"},
                },
                "required": ["issue_key", "comment"],
            },
        ),
        types.Tool(
            name="list_boards",
            description=(
                "列出 Jira 的 boards（看板）。查詢 sprint 前必須先知道 board ID。"
                "當使用者問 sprint 相關問題時，先呼叫這個取得 board ID。"
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "project_key": {
                        "type": "string",
                        "description": "過濾特定專案的 boards（選填）",
                    }
                },
                "required": [],
            },
        ),
        types.Tool(
            name="list_sprints",
            description=(
                "列出指定 board 的 sprints。"
                "當使用者問「目前 sprint」、「active sprint」時使用。"
                "需要先知道 board ID（用 list_boards 取得）。"
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "board_id": {"type": "integer", "description": "Board ID（數字）"},
                    "state": {
                        "type": "string",
                        "enum": ["active", "future", "closed"],
                        "description": "Sprint 狀態，預設 active",
                        "default": "active",
                    },
                },
                "required": ["board_id"],
            },
        ),
        types.Tool(
            name="get_sprint_issues",
            description=(
                "取得指定 sprint 中的所有 issues。"
                "當使用者問「這個 sprint 有什麼任務」時使用。"
                "需要先用 list_sprints 取得 sprint ID。"
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "sprint_id": {"type": "integer", "description": "Sprint ID（數字）"}
                },
                "required": ["sprint_id"],
            },
        ),
    ]


# ── 工具執行 ────────────────────────────────────────────────────────────────────
@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    try:
        jira = get_jira()

        if name == "list_projects":
            projects = jira.list_projects()
            return [types.TextContent(type="text", text=_format_json(projects))]

        elif name == "get_issue":
            issue = jira.get_issue(_validate_issue_key(arguments["issue_key"]))
            return [types.TextContent(type="text", text=_format_issue(issue))]

        elif name == "search_issues":
            max_results = min(int(arguments.get("max_results", 20)), 50)
            issues = jira.search_issues(
                arguments["jql"],
                max_results,
            )
            if not issues:
                return [types.TextContent(type="text", text="沒有找到符合條件的 issues")]
            text = f"找到 {len(issues)} 個 issues：\n\n"
            text += "\n".join(_format_issue_brief(i) for i in issues)
            return [types.TextContent(type="text", text=text)]

        elif name == "create_issue":
            result = jira.create_issue(
                project_key=_validate_project_key(arguments["project_key"]),
                summary=arguments["summary"],
                issue_type=arguments.get("issue_type", "Task"),
                description=arguments.get("description", ""),
                priority=arguments.get("priority", "Medium"),
                labels=arguments.get("labels"),
            )
            return [types.TextContent(type="text", text=_format_json(result))]

        elif name == "update_issue":
            _validate_issue_key(arguments["issue_key"])
            fields = {}
            if "summary" in arguments:
                fields["summary"] = arguments["summary"]
            if "priority" in arguments:
                fields["priority"] = {"name": arguments["priority"]}
            if "description" in arguments:
                fields["description"] = {
                    "type": "doc",
                    "version": 1,
                    "content": [
                        {
                            "type": "paragraph",
                            "content": [{"type": "text", "text": arguments["description"]}],
                        }
                    ],
                }
            result = jira.update_issue(arguments["issue_key"], fields)
            return [types.TextContent(type="text", text=_format_json(result))]

        elif name == "add_comment":
            result = jira.add_comment(_validate_issue_key(arguments["issue_key"]), arguments["comment"])
            return [types.TextContent(type="text", text=_format_json(result))]

        elif name == "list_boards":
            boards = jira.list_boards(arguments.get("project_key"))
            return [types.TextContent(type="text", text=_format_json(boards))]

        elif name == "list_sprints":
            sprints = jira.list_sprints(
                arguments["board_id"],
                arguments.get("state", "active"),
            )
            return [types.TextContent(type="text", text=_format_json(sprints))]

        elif name == "get_sprint_issues":
            issues = jira.get_sprint_issues(arguments["sprint_id"])
            if not issues:
                return [types.TextContent(type="text", text="這個 sprint 沒有 issues")]
            text = f"Sprint {arguments['sprint_id']} 共有 {len(issues)} 個 issues：\n\n"
            text += "\n".join(_format_issue_brief(i) for i in issues)
            return [types.TextContent(type="text", text=text)]

        else:
            return [types.TextContent(type="text", text=f"未知的工具：{name}")]

    except ValueError as e:
        return [types.TextContent(type="text", text=f"設定錯誤：{e}")]
    except Exception as e:
        return [types.TextContent(type="text", text=f"執行失敗：{type(e).__name__}: {e}")]


# ── 格式化工具 ──────────────────────────────────────────────────────────────────
def _format_json(data) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2)


def _format_issue(issue: dict) -> str:
    lines = [
        f"Issue: {issue['key']}",
        f"標題: {issue['summary']}",
        f"類型: {issue['issue_type']}",
        f"狀態: {issue['status']}",
        f"優先級: {issue['priority']}",
        f"指派人: {issue['assignee']}",
        f"回報人: {issue['reporter']}",
        f"建立日期: {issue['created']}",
        f"更新日期: {issue['updated']}",
    ]
    if issue.get("labels"):
        lines.append(f"標籤: {', '.join(issue['labels'])}")
    if issue.get("story_points"):
        lines.append(f"Story Points: {issue['story_points']}")
    if issue.get("description"):
        lines.append(f"描述: {issue['description'][:200]}")
    lines.append(f"連結: {issue['url']}")
    return "\n".join(lines)


def _format_issue_brief(issue: dict) -> str:
    return (
        f"[{issue['key']}] {issue['summary']}\n"
        f"  狀態: {issue['status']} | 優先級: {issue.get('priority', '-')} | "
        f"指派人: {issue['assignee']}"
    )


# ── 啟動 ────────────────────────────────────────────────────────────────────────
async def main():
    print("Jira MCP server 啟動中...", file=sys.stderr)
    async with stdio_server() as (read_stream, write_stream):
        await app.run(read_stream, write_stream, app.create_initialization_options())


if __name__ == "__main__":
    asyncio.run(main())
