# -*- coding: utf-8 -*-
"""
研究助理代理人

整合 Tool Use + Agent Loop：
Claude 自主決定要搜尋什麼、如何整理，最後輸出完整報告。

執行方式：
    python demo_research_agent.py --topic "量子計算"
    python demo_research_agent.py --topic "Python asyncio 的工作原理"
"""

import sys
import json
import math
import datetime
import argparse
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

import anthropic
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / ".env")
client = anthropic.Anthropic()

# ── 工具實作 ──────────────────────────────────────────────────────────────────

def search_web(query: str) -> dict:
    """模擬網路搜尋（實際使用時換成真實搜尋 API）"""
    mock_results = {
        "量子計算": [
            {"title": "量子計算基礎", "snippet": "量子計算利用量子力學的疊加和纏繞原理，處理某些問題比傳統電腦快指數倍。"},
            {"title": "量子位元（Qubit）", "snippet": "量子位元可以同時是 0 和 1（疊加態），這是量子計算強大的根源。"},
        ],
        "Python asyncio": [
            {"title": "asyncio 工作原理", "snippet": "asyncio 使用事件迴圈（event loop）和協程（coroutine）實現非同步 I/O。"},
            {"title": "async/await 語法", "snippet": "async def 定義協程，await 暫停執行等待結果，期間事件迴圈可執行其他任務。"},
        ],
    }
    # 模糊匹配
    for key in mock_results:
        if key in query or query in key:
            return {"results": mock_results[key], "query": query}
    return {"results": [{"title": "搜尋結果", "snippet": f"關於 '{query}' 的相關資訊"}], "query": query}


def calculate(expression: str) -> dict:
    """安全計算"""
    try:
        allowed = {k: v for k, v in math.__dict__.items() if not k.startswith("_")}
        result = eval(expression, {"__builtins__": {}}, allowed)  # noqa: S307
        return {"result": result}
    except Exception as e:
        return {"error": str(e)}


def save_note(title: str, content: str) -> dict:
    """儲存筆記到檔案"""
    notes_dir = Path(".claude/agent_notes")
    notes_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{title.replace(' ', '_')}_{datetime.datetime.now().strftime('%H%M%S')}.md"
    filepath = notes_dir / filename
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(f"# {title}\n\n{content}")
    return {"saved": str(filepath)}


# ── 工具定義 ──────────────────────────────────────────────────────────────────

TOOLS = [
    {
        "name": "search_web",
        "description": "搜尋網路取得最新資訊。當需要查詢某個主題的資料時使用。",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "搜尋關鍵字"}
            },
            "required": ["query"]
        }
    },
    {
        "name": "calculate",
        "description": "計算數學運算式。需要數值計算時使用。",
        "input_schema": {
            "type": "object",
            "properties": {
                "expression": {"type": "string", "description": "數學運算式"}
            },
            "required": ["expression"]
        }
    },
    {
        "name": "save_note",
        "description": "把重要資訊儲存成筆記。找到值得保留的資訊時使用。",
        "input_schema": {
            "type": "object",
            "properties": {
                "title": {"type": "string", "description": "筆記標題"},
                "content": {"type": "string", "description": "筆記內容（Markdown 格式）"}
            },
            "required": ["title", "content"]
        }
    }
]

TOOL_MAP = {
    "search_web": search_web,
    "calculate": calculate,
    "save_note": save_note,
}

SYSTEM_PROMPT = """
你是一個專業的研究助理，幫使用者深入研究主題並產出報告。

工作流程：
1. 用 search_web 搜尋主題的基本資訊
2. 搜尋更具體的子主題
3. 用 save_note 儲存重要發現
4. 整合所有資訊，輸出一份結構清晰的 Markdown 報告

報告格式：
## 主題名稱
### 核心概念
### 主要應用或特色
### 重要數據或比較（如有）
### 結論

安全限制：只搜尋和整理資訊，不執行任何系統操作。
"""


# ── Agent Loop ────────────────────────────────────────────────────────────────

def run_research_agent(topic: str, verbose: bool = True) -> str:
    messages = [{"role": "user", "content": f"請幫我深入研究以下主題，最後輸出一份完整報告：{topic}"}]
    step = 0
    max_steps = 8

    if verbose:
        print(f"\n開始研究：{topic}")
        print("=" * 50)

    while step < max_steps:
        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=2048,
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=messages
        )

        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason == "end_turn":
            for block in response.content:
                if hasattr(block, "text"):
                    return block.text
            return "研究完成"

        if response.stop_reason == "tool_use":
            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    if verbose:
                        print(f"\n步驟 {step+1}：呼叫 {block.name}({json.dumps(block.input, ensure_ascii=False)[:60]}...)")
                    func = TOOL_MAP.get(block.name)
                    try:
                        result = func(**block.input) if func else {"error": "工具不存在"}
                    except Exception as e:
                        result = {"error": str(e)}
                    if verbose:
                        print(f"  結果：{str(result)[:80]}...")
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": json.dumps(result, ensure_ascii=False)
                    })
            messages.append({"role": "user", "content": tool_results})

        step += 1

    return f"達到最大步驟數（{max_steps}），以下是目前進度：\n" + str(messages[-1])


# ── 主程式 ────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="研究助理代理人")
    parser.add_argument("--topic", type=str, default="Python asyncio 的工作原理",
                        help="研究主題")
    parser.add_argument("--quiet", action="store_true", help="不顯示工具呼叫過程")
    args = parser.parse_args()

    result = run_research_agent(args.topic, verbose=not args.quiet)
    print("\n" + "=" * 50)
    print("最終報告：")
    print("=" * 50)
    print(result)


if __name__ == "__main__":
    main()
