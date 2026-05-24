# -*- coding: utf-8 -*-
"""
Jira REST API v3 封裝

這個模組處理所有和 Jira API 的通訊，
MCP 工具透過這個 client 操作 Jira。
"""

import base64
import os
from typing import Any

import requests
from dotenv import load_dotenv

load_dotenv()


class JiraClient:
    def __init__(self):
        self.base_url = os.getenv("JIRA_URL", "").rstrip("/")
        self.email = os.getenv("JIRA_EMAIL", "")
        self.api_token = os.getenv("JIRA_API_TOKEN", "")

        if not all([self.base_url, self.email, self.api_token]):
            raise ValueError(
                "缺少 Jira 設定，請確認 .env 有設定 JIRA_URL、JIRA_EMAIL、JIRA_API_TOKEN"
            )

        # Basic Auth：base64 編碼的 email:token
        credentials = f"{self.email}:{self.api_token}"
        encoded = base64.b64encode(credentials.encode()).decode()
        self.headers = {
            "Authorization": f"Basic {encoded}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    def _get(self, endpoint: str, params: dict = None) -> dict:
        url = f"{self.base_url}/rest/api/3/{endpoint}"
        response = requests.get(url, headers=self.headers, params=params, timeout=15)
        response.raise_for_status()
        return response.json()

    def _post(self, endpoint: str, data: dict) -> dict:
        url = f"{self.base_url}/rest/api/3/{endpoint}"
        response = requests.post(url, headers=self.headers, json=data, timeout=15)
        response.raise_for_status()
        return response.json()

    def _put(self, endpoint: str, data: dict) -> dict:
        url = f"{self.base_url}/rest/api/3/{endpoint}"
        response = requests.put(url, headers=self.headers, json=data, timeout=15)
        response.raise_for_status()
        # PUT 通常回傳 204 No Content
        if response.status_code == 204:
            return {"success": True}
        return response.json()

    # ── 專案 ──────────────────────────────────────────────────────────────────

    def list_projects(self) -> list[dict]:
        result = self._get("project/search", {"maxResults": 50, "orderBy": "name"})
        return [
            {
                "key": p["key"],
                "name": p["name"],
                "type": p.get("projectTypeKey", ""),
                "lead": p.get("lead", {}).get("displayName", ""),
            }
            for p in result.get("values", [])
        ]

    # ── Issues ────────────────────────────────────────────────────────────────

    def get_issue(self, issue_key: str) -> dict:
        data = self._get(f"issue/{issue_key}")
        fields = data.get("fields", {})
        return {
            "key": data["key"],
            "summary": fields.get("summary", ""),
            "status": fields.get("status", {}).get("name", ""),
            "priority": fields.get("priority", {}).get("name", ""),
            "assignee": (fields.get("assignee") or {}).get("displayName", "未指派"),
            "reporter": (fields.get("reporter") or {}).get("displayName", ""),
            "issue_type": fields.get("issuetype", {}).get("name", ""),
            "description": self._extract_description(fields.get("description")),
            "created": fields.get("created", "")[:10],
            "updated": fields.get("updated", "")[:10],
            "labels": fields.get("labels", []),
            "story_points": fields.get("story_points") or fields.get("customfield_10016"),
            "url": f"{self.base_url}/browse/{data['key']}",
        }

    def search_issues(self, jql: str, max_results: int = 20) -> list[dict]:
        data = self._post(
            "search",
            {
                "jql": jql,
                "maxResults": max_results,
                "fields": ["summary", "status", "priority", "assignee", "issuetype", "updated"],
            },
        )
        issues = []
        for item in data.get("issues", []):
            fields = item.get("fields", {})
            issues.append({
                "key": item["key"],
                "summary": fields.get("summary", ""),
                "status": fields.get("status", {}).get("name", ""),
                "priority": (fields.get("priority") or {}).get("name", ""),
                "assignee": (fields.get("assignee") or {}).get("displayName", "未指派"),
                "type": fields.get("issuetype", {}).get("name", ""),
                "updated": fields.get("updated", "")[:10],
                "url": f"{self.base_url}/browse/{item['key']}",
            })
        return issues

    def create_issue(
        self,
        project_key: str,
        summary: str,
        issue_type: str = "Task",
        description: str = "",
        priority: str = "Medium",
        assignee_account_id: str = None,
        labels: list[str] = None,
    ) -> dict:
        fields: dict[str, Any] = {
            "project": {"key": project_key},
            "summary": summary,
            "issuetype": {"name": issue_type},
            "priority": {"name": priority},
        }

        if description:
            # Jira API v3 用 Atlassian Document Format
            fields["description"] = {
                "type": "doc",
                "version": 1,
                "content": [
                    {
                        "type": "paragraph",
                        "content": [{"type": "text", "text": description}],
                    }
                ],
            }

        if assignee_account_id:
            fields["assignee"] = {"accountId": assignee_account_id}

        if labels:
            fields["labels"] = labels

        result = self._post("issue", {"fields": fields})
        return {
            "key": result["key"],
            "url": f"{self.base_url}/browse/{result['key']}",
            "message": f"Issue {result['key']} 建立成功",
        }

    def update_issue(self, issue_key: str, fields: dict) -> dict:
        """
        更新 issue 欄位。fields 例如：
        {"summary": "新標題", "priority": {"name": "High"}}
        """
        self._put(f"issue/{issue_key}", {"fields": fields})
        return {"success": True, "message": f"{issue_key} 更新成功"}

    def add_comment(self, issue_key: str, comment: str) -> dict:
        result = self._post(
            f"issue/{issue_key}/comment",
            {
                "body": {
                    "type": "doc",
                    "version": 1,
                    "content": [
                        {
                            "type": "paragraph",
                            "content": [{"type": "text", "text": comment}],
                        }
                    ],
                }
            },
        )
        return {
            "comment_id": result.get("id"),
            "author": result.get("author", {}).get("displayName", ""),
            "message": f"留言已新增到 {issue_key}",
        }

    # ── Sprints ───────────────────────────────────────────────────────────────

    def list_sprints(self, board_id: int, state: str = "active") -> list[dict]:
        """state: active, future, closed"""
        try:
            result = self._get(
                f"board/{board_id}/sprint",
                {"state": state, "maxResults": 20},
            )
            return [
                {
                    "id": s["id"],
                    "name": s["name"],
                    "state": s["state"],
                    "start_date": s.get("startDate", "")[:10],
                    "end_date": s.get("endDate", "")[:10],
                }
                for s in result.get("values", [])
            ]
        except requests.HTTPError as e:
            if e.response.status_code == 404:
                return [{"error": f"找不到 board {board_id}，請確認 board ID 是否正確"}]
            raise

    def get_sprint_issues(self, sprint_id: int) -> list[dict]:
        result = self._get(
            f"sprint/{sprint_id}/issue",
            {"maxResults": 50, "fields": "summary,status,assignee,priority,issuetype"},
        )
        issues = []
        for item in result.get("issues", []):
            fields = item.get("fields", {})
            issues.append({
                "key": item["key"],
                "summary": fields.get("summary", ""),
                "status": fields.get("status", {}).get("name", ""),
                "assignee": (fields.get("assignee") or {}).get("displayName", "未指派"),
                "type": fields.get("issuetype", {}).get("name", ""),
            })
        return issues

    def list_boards(self, project_key: str = None) -> list[dict]:
        params = {"maxResults": 20}
        if project_key:
            params["projectKeyOrId"] = project_key
        result = self._get("board", params)
        return [
            {"id": b["id"], "name": b["name"], "type": b.get("type", "")}
            for b in result.get("values", [])
        ]

    # ── 工具方法 ──────────────────────────────────────────────────────────────

    @staticmethod
    def _extract_description(desc_obj) -> str:
        if not desc_obj:
            return ""
        if isinstance(desc_obj, str):
            return desc_obj
        # Atlassian Document Format → 純文字
        texts = []
        for block in desc_obj.get("content", []):
            for inline in block.get("content", []):
                if inline.get("type") == "text":
                    texts.append(inline.get("text", ""))
        return " ".join(texts)
