# -*- coding: utf-8 -*-
"""
PreToolUse hook：記錄 Jira 寫入操作到 jira_write_log.txt

在 create_issue、update_issue、add_comment 執行前觸發。
記錄工具名稱和輸入，方便事後審計。

Hook 輸出說明：
- 不輸出 = 允許繼續執行
- 輸出 JSON {"hookSpecificOutput": {"permissionDecision": "deny"}} = 阻擋執行
"""

import sys
import json
import datetime
from pathlib import Path

def main():
    try:
        data = json.loads(sys.stdin.read())
    except json.JSONDecodeError:
        return

    tool_name = data.get("tool_name", "unknown")
    tool_input = data.get("tool_input", {})

    log_path = Path(".claude/jira_write_log.txt")
    log_path.parent.mkdir(exist_ok=True)

    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(f"[{now}] {tool_name}\n")
        f.write(f"  input: {json.dumps(tool_input, ensure_ascii=False)}\n")
        f.write("\n")

    # 不輸出任何東西 = 允許繼續執行
    # 如果要阻擋，改成：
    # print(json.dumps({"hookSpecificOutput": {"permissionDecision": "deny"}}))


if __name__ == "__main__":
    main()
