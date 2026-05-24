# -*- coding: utf-8 -*-
"""
PostToolUse hook：記錄每次工具呼叫到 session_log.txt

Hook 運作方式：
- Claude Code 透過 stdin 傳入 JSON：{"tool_name": "...", "tool_input": {...}, ...}
- Hook 把工具名稱和時間寫到 log 檔
- 不輸出任何東西（stdout 空白 = 不干預 Claude 行為）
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
    log_path = Path(".claude/session_log.txt")
    log_path.parent.mkdir(exist_ok=True)

    now = datetime.datetime.now().strftime("%H:%M:%S")
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(f"{now} [{tool_name}]\n")


if __name__ == "__main__":
    main()
