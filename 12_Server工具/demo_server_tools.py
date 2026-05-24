# -*- coding: utf-8 -*-
"""
Server-side Tools 示範

展示 Anthropic 代管工具的使用：
- search：web_search 搜尋最新資訊
- code：code_execution 執行 Python 計算
- combined：搜尋 + 執行組合

執行方式：
    python demo_server_tools.py --demo search
    python demo_server_tools.py --demo code
    python demo_server_tools.py --demo combined
"""

import sys
import argparse
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

import anthropic
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / ".env")
client = anthropic.Anthropic()


def run_with_server_tools(question: str, tools: list) -> str:
    """使用 server-side tools 回答問題"""
    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=2048,
        tools=tools,
        messages=[{"role": "user", "content": question}]
    )
    # 找到最後一個 text block
    for block in reversed(response.content):
        if hasattr(block, "text"):
            return block.text
    return "（無文字回應）"


def demo_search():
    print("=" * 60)
    print("Demo：web_search - 搜尋最新資訊")
    print("=" * 60)

    tools = [{"type": "web_search_20250305", "name": "web_search"}]
    question = "Claude AI 最新發布的模型是什麼？有哪些新功能？"

    print(f"問：{question}\n")
    print("搜尋中...")
    print(run_with_server_tools(question, tools))


def demo_code():
    print("=" * 60)
    print("Demo：code_execution - 執行 Python 計算")
    print("=" * 60)

    tools = [{"type": "code_execution_20250522", "name": "code_execution"}]
    question = "計算 1 到 100 的質數，並統計共有幾個。用 Python 實作並執行。"

    print(f"問：{question}\n")
    print("執行中...")
    print(run_with_server_tools(question, tools))


def demo_combined():
    print("=" * 60)
    print("Demo：web_search + code_execution 組合")
    print("=" * 60)

    tools = [
        {"type": "web_search_20250305", "name": "web_search"},
        {"type": "code_execution_20250522", "name": "code_execution"},
    ]
    question = "搜尋台灣前 5 大科技公司（台積電、鴻海等），然後用 Python 建立一個假設的市值比較表並列印出來。"

    print(f"問：{question}\n")
    print("搜尋和執行中...")
    print(run_with_server_tools(question, tools))


DEMOS = {"search": demo_search, "code": demo_code, "combined": demo_combined}


def main():
    parser = argparse.ArgumentParser(description="Server-side Tools 示範")
    parser.add_argument("--demo", choices=list(DEMOS.keys()), default="search")
    args = parser.parse_args()
    DEMOS[args.demo]()


if __name__ == "__main__":
    main()
