# -*- coding: utf-8 -*-
"""
Stop hook：session 結束時在 log 加分隔線
"""

import sys
import json
import datetime
from pathlib import Path

def main():
    try:
        json.loads(sys.stdin.read())  # 讀取但不需要內容
    except json.JSONDecodeError:
        pass

    log_path = Path(".claude/session_log.txt")
    if log_path.exists():
        now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(f"\n--- 對話結束 {now} ---\n\n")

if __name__ == "__main__":
    main()
