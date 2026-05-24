# -*- coding: utf-8 -*-
"""
Jira 連線測試

在使用 MCP server 之前，先用這個腳本確認 API 金鑰設定正確。

執行方式：
    python test_connection.py
"""

import sys
sys.stdout.reconfigure(encoding="utf-8")

from jira_client import JiraClient


def main():
    print("🔍 測試 Jira API 連線...\n")

    try:
        jira = JiraClient()
        print(f"✅ 設定讀取成功")
        print(f"   Jira URL: {jira.base_url}")
        print(f"   Email: {jira.email}")
        print(f"   Token: {'*' * 8}{jira.api_token[-4:] if len(jira.api_token) > 4 else '****'}\n")
    except ValueError as e:
        print(f"❌ 設定錯誤：{e}")
        print("\n請確認 .env 檔案中有設定：")
        print("  JIRA_URL=https://yourcompany.atlassian.net")
        print("  JIRA_EMAIL=your@email.com")
        print("  JIRA_API_TOKEN=your_token")
        return

    print("📋 嘗試取得專案列表...")
    try:
        projects = jira.list_projects()
        if projects:
            print(f"✅ 連線成功！找到 {len(projects)} 個專案：")
            for p in projects[:5]:
                print(f"   [{p['key']}] {p['name']}")
            if len(projects) > 5:
                print(f"   ... 還有 {len(projects) - 5} 個")
        else:
            print("✅ 連線成功，但沒有找到任何專案（可能是權限問題）")
    except Exception as e:
        print(f"❌ API 呼叫失敗：{e}")
        print("\n可能原因：")
        print("  1. API Token 不正確")
        print("  2. JIRA_URL 格式錯誤（不要加結尾的斜線）")
        print("  3. 帳號沒有讀取專案的權限")


if __name__ == "__main__":
    main()
