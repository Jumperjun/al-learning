# -*- coding: utf-8 -*-
"""
第一個 MCP Server - 包含 3 個示範工具

執行方式：
    python server.py

這個 server 通常不是直接執行，而是被 client 當作 subprocess 啟動。
直接執行只會看到等待輸入的狀態，這是正常的。
"""

import sys
import asyncio
import ast
import math
import operator
import random
from datetime import datetime

sys.stdout.reconfigure(encoding="utf-8")

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp import types

# 建立 MCP server 實例，名稱就是這個工具集的識別名
app = Server("hello-mcp")


# ── 工具 1：計算機 ──────────────────────────────────────────────────────────────
@app.list_tools()
async def list_tools() -> list[types.Tool]:
    """宣告這個 server 提供的所有工具"""
    return [
        types.Tool(
            name="calculate",
            description=(
                "執行數學計算。支援加減乘除、次方、開根號等運算。"
                "當使用者問數學問題時使用，例如：計算 15% 的折扣、算面積。"
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "expression": {
                        "type": "string",
                        "description": "數學算式，例如 '2 + 3 * 4' 或 'sqrt(16)'",
                    }
                },
                "required": ["expression"],
            },
        ),
        types.Tool(
            name="transform_text",
            description=(
                "對文字進行轉換。可以轉大寫、小寫、反轉、計算字數。"
                "當使用者要轉換文字格式時使用。"
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "text": {"type": "string", "description": "要處理的文字"},
                    "operation": {
                        "type": "string",
                        "enum": ["uppercase", "lowercase", "reverse", "word_count"],
                        "description": "操作類型：uppercase(大寫)、lowercase(小寫)、reverse(反轉)、word_count(字數)",
                    },
                },
                "required": ["text", "operation"],
            },
        ),
        types.Tool(
            name="get_quote",
            description=(
                "取得一句隨機的程式設計名言或激勵語錄。"
                "當使用者需要靈感、鼓勵，或隨便想要一句話時使用。"
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "category": {
                        "type": "string",
                        "enum": ["programming", "motivation", "random"],
                        "description": "名言類型，預設為 random",
                    }
                },
                "required": [],
            },
        ),
    ]


# ── 工具執行邏輯 ────────────────────────────────────────────────────────────────
@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    """當 Claude 決定呼叫某個工具時，這裡處理實際執行"""

    if name == "calculate":
        return await _calculate(arguments["expression"])

    elif name == "transform_text":
        return await _transform_text(arguments["text"], arguments["operation"])

    elif name == "get_quote":
        category = arguments.get("category", "random")
        return await _get_quote(category)

    else:
        return [types.TextContent(type="text", text=f"未知的工具：{name}")]


_SAFE_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
    ast.Mod: operator.mod,
}
_SAFE_FUNCS = {
    name: getattr(math, name)
    for name in ("sqrt", "sin", "cos", "tan", "log", "log10", "ceil", "floor", "abs", "pi", "e")
}


def _safe_eval(node):
    """用 AST walk 取代 eval()，只允許數學運算，防止程式碼注入。"""
    if isinstance(node, ast.Expression):
        return _safe_eval(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.Name) and node.id in _SAFE_FUNCS:
        return _SAFE_FUNCS[node.id]
    if isinstance(node, ast.BinOp) and type(node.op) in _SAFE_OPS:
        return _SAFE_OPS[type(node.op)](_safe_eval(node.left), _safe_eval(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _SAFE_OPS:
        return _SAFE_OPS[type(node.op)](_safe_eval(node.operand))
    if isinstance(node, ast.Call):
        func = _safe_eval(node.func)
        if callable(func) and func in _SAFE_FUNCS.values():
            args = [_safe_eval(a) for a in node.args]
            return func(*args)
    raise ValueError(f"不允許的運算：{ast.dump(node)}")


async def _calculate(expression: str) -> list[types.TextContent]:
    try:
        tree = ast.parse(expression, mode="eval")
        result = _safe_eval(tree)
        return [types.TextContent(type="text", text=f"{expression} = {result}")]
    except (ValueError, ZeroDivisionError, TypeError) as e:
        return [types.TextContent(type="text", text=f"計算錯誤：{e}")]
    except SyntaxError:
        return [types.TextContent(type="text", text="語法錯誤：請輸入有效的數學算式")]


async def _transform_text(text: str, operation: str) -> list[types.TextContent]:
    if operation == "uppercase":
        result = text.upper()
    elif operation == "lowercase":
        result = text.lower()
    elif operation == "reverse":
        result = text[::-1]
    elif operation == "word_count":
        words = len(text.split())
        chars = len(text)
        result = f"字數：{words} 個詞，{chars} 個字元"
    else:
        result = f"未知操作：{operation}"

    return [types.TextContent(type="text", text=result)]


async def _get_quote(category: str) -> list[types.TextContent]:
    quotes = {
        "programming": [
            "任何足夠進階的技術，都與魔法無異。— Arthur C. Clarke",
            "先讓它跑起來，再讓它正確，最後讓它快。— Kent Beck",
            "程式是寫給人讀的，只是順便能被機器執行。— Harold Abelson",
            "除錯比寫程式難兩倍，所以如果你寫了盡可能聰明的程式，定義上你還不夠聰明來除錯它。— Brian Kernighan",
        ],
        "motivation": [
            "開始是最難的部分。一旦開始，其餘的都跟著來了。",
            "完成比完美更重要。",
            "每個專家都曾是新手。",
            "學習的最佳時機是現在。",
        ],
    }

    if category == "random":
        category = random.choice(["programming", "motivation"])

    selected_quotes = quotes.get(category, quotes["motivation"])
    quote = random.choice(selected_quotes)
    timestamp = datetime.now().strftime("%H:%M")

    return [types.TextContent(type="text", text=f"[{timestamp}] {quote}")]


# ── 啟動 server ─────────────────────────────────────────────────────────────────
async def main():
    print("MCP server 啟動中... (等待 client 連線)", file=sys.stderr)
    async with stdio_server() as (read_stream, write_stream):
        await app.run(read_stream, write_stream, app.create_initialization_options())


if __name__ == "__main__":
    asyncio.run(main())
