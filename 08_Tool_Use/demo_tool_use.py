# -*- coding: utf-8 -*-
"""
Tool Use 示範

展示如何讓 Claude 呼叫自訂工具：
- calculator：數學計算工具
- weather：天氣查詢（模擬）
- multi：多工具循環對話

執行方式：
    python demo_tool_use.py
    python demo_tool_use.py --demo calculator
    python demo_tool_use.py --demo weather
    python demo_tool_use.py --demo multi
"""

import sys
import json
import math
import argparse
import datetime
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

import anthropic
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / ".env")
client = anthropic.Anthropic()


# ── 工具實作 ──────────────────────────────────────────────────────────────────

def calculate(expression: str) -> dict:
    """安全的數學計算"""
    try:
        allowed = {k: v for k, v in math.__dict__.items() if not k.startswith("_")}
        result = eval(expression, {"__builtins__": {}}, allowed)  # noqa: S307
        return {"result": result, "expression": expression}
    except Exception as e:
        return {"error": str(e)}


def get_weather(city: str, unit: str = "celsius") -> dict:
    """模擬天氣 API（實際使用時換成真實 API）"""
    mock_data = {
        "台北": {"temp": 28, "condition": "多雲"},
        "東京": {"temp": 22, "condition": "晴天"},
        "紐約": {"temp": 15, "condition": "下雨"},
    }
    data = mock_data.get(city, {"temp": 20, "condition": "未知"})
    temp = data["temp"] if unit == "celsius" else data["temp"] * 9 / 5 + 32
    return {"city": city, "temperature": temp, "unit": unit, "condition": data["condition"]}


def get_current_time() -> dict:
    """取得現在時間"""
    now = datetime.datetime.now()
    return {"datetime": now.strftime("%Y-%m-%d %H:%M:%S"), "weekday": now.strftime("%A")}


# ── 工具定義（JSON Schema）────────────────────────────────────────────────────

TOOLS = [
    {
        "name": "calculate",
        "description": "計算數學運算式。當使用者問數學問題或需要計算時使用。支援 +、-、*、/、** 和 math 函數（sqrt、sin、cos 等）。",
        "input_schema": {
            "type": "object",
            "properties": {
                "expression": {
                    "type": "string",
                    "description": "數學運算式，例如 '2 + 3 * 4' 或 'sqrt(16)'"
                }
            },
            "required": ["expression"]
        }
    },
    {
        "name": "get_weather",
        "description": "取得城市的目前天氣。當使用者詢問天氣時使用。",
        "input_schema": {
            "type": "object",
            "properties": {
                "city": {"type": "string", "description": "城市名稱，例如 '台北'"},
                "unit": {"type": "string", "enum": ["celsius", "fahrenheit"], "description": "溫度單位"}
            },
            "required": ["city"]
        }
    },
    {
        "name": "get_current_time",
        "description": "取得目前的日期和時間。當使用者問現在幾點或今天幾號時使用。",
        "input_schema": {"type": "object", "properties": {}}
    }
]

TOOL_MAP = {
    "calculate": calculate,
    "get_weather": get_weather,
    "get_current_time": get_current_time,
}


# ── 核心：agentic loop ─────────────────────────────────────────────────────────

def run_with_tools(question: str, verbose: bool = True) -> str:
    messages = [{"role": "user", "content": question}]

    while True:
        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=1024,
            tools=TOOLS,
            messages=messages
        )

        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason == "end_turn":
            for block in response.content:
                if hasattr(block, "text"):
                    return block.text

        if response.stop_reason == "tool_use":
            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    if verbose:
                        print(f"  → 呼叫工具：{block.name}({json.dumps(block.input, ensure_ascii=False)})")
                    func = TOOL_MAP.get(block.name)
                    result = func(**block.input) if func else {"error": "工具不存在"}
                    if verbose:
                        print(f"  ← 結果：{result}")
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": json.dumps(result, ensure_ascii=False)
                    })
            messages.append({"role": "user", "content": tool_results})


# ── Demo 1：計算機 ─────────────────────────────────────────────────────────────

def demo_calculator():
    print("=" * 60)
    print("Demo 1：計算機工具")
    print("=" * 60)
    questions = [
        "15 的平方根是多少？",
        "如果一個圓的半徑是 7，面積是多少？（用 π 計算）",
    ]
    for q in questions:
        print(f"\n問：{q}")
        print(f"答：{run_with_tools(q)}")


# ── Demo 2：天氣查詢 ───────────────────────────────────────────────────────────

def demo_weather():
    print("=" * 60)
    print("Demo 2：天氣查詢工具")
    print("=" * 60)
    q = "台北和東京今天天氣怎樣？哪個城市比較熱？"
    print(f"\n問：{q}")
    print(f"答：{run_with_tools(q)}")


# ── Demo 3：多工具組合 ─────────────────────────────────────────────────────────

def demo_multi():
    print("=" * 60)
    print("Demo 3：多工具循環（Claude 自動決定呼叫哪些工具）")
    print("=" * 60)
    q = "現在幾點？台北天氣幾度？然後幫我算溫度的平方是多少？"
    print(f"\n問：{q}")
    print("\n工具呼叫過程：")
    answer = run_with_tools(q, verbose=True)
    print(f"\n最終回答：{answer}")


# ── 主程式 ─────────────────────────────────────────────────────────────────────

DEMOS = {"calculator": demo_calculator, "weather": demo_weather, "multi": demo_multi}


def main():
    parser = argparse.ArgumentParser(description="Tool Use 示範")
    parser.add_argument("--demo", choices=list(DEMOS.keys()), default=None)
    args = parser.parse_args()

    if args.demo:
        DEMOS[args.demo]()
    else:
        for demo_fn in DEMOS.values():
            demo_fn()
            print()


if __name__ == "__main__":
    main()
