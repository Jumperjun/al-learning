# -*- coding: utf-8 -*-
"""
MCP 測試客戶端 - 直接呼叫工具並印出完整的 JSON 訊息

這個腳本讓你看到 MCP 協議底層的實際訊息，
幫助你理解「Claude 和 MCP server 之間到底在說什麼」。

執行方式：
    python test_client.py
"""

import sys
import asyncio
import json

sys.stdout.reconfigure(encoding="utf-8")

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


def print_json(label: str, data: object, color: str = "cyan"):
    colors = {"cyan": "\033[96m", "green": "\033[92m", "yellow": "\033[93m", "reset": "\033[0m"}
    print(f"\n{colors[color]}{'─'*60}")
    print(f"  {label}")
    print(f"{'─'*60}{colors['reset']}")
    print(json.dumps(data if isinstance(data, dict) else str(data), indent=2, ensure_ascii=False))


async def main():
    print("\n🚀 MCP 客戶端測試開始")
    print("這個腳本會啟動 server.py，然後呼叫每個工具\n")

    server_params = StdioServerParameters(
        command="python",
        args=["server.py"],
        cwd=None,
    )

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:

            # ── Step 1: 初始化 ───────────────────────────────────────────────
            print("📡 Step 1: 初始化連線")
            await session.initialize()
            print("   ✅ 連線成功")

            # ── Step 2: 列出工具 ─────────────────────────────────────────────
            print("\n📋 Step 2: 取得工具列表")
            tools_result = await session.list_tools()

            tools_data = [
                {
                    "name": t.name,
                    "description": t.description[:50] + "..." if len(t.description) > 50 else t.description,
                }
                for t in tools_result.tools
            ]
            print_json("tools/list 回應（工具列表）", {"tools": tools_data}, "cyan")
            print(f"\n   找到 {len(tools_result.tools)} 個工具：{[t.name for t in tools_result.tools]}")

            # ── Step 3: 呼叫 calculate ───────────────────────────────────────
            print("\n\n🔧 Step 3: 呼叫 calculate 工具")
            expression = "sqrt(144) + 2**10"
            print(f"   算式：{expression}")

            calc_result = await session.call_tool("calculate", {"expression": expression})
            print_json(f"tools/call 回應（calculate）", {"result": calc_result.content[0].text}, "green")

            # ── Step 4: 呼叫 transform_text ─────────────────────────────────
            print("\n\n🔧 Step 4: 呼叫 transform_text 工具")
            text = "Hello MCP World"
            print(f"   文字：{text}，操作：word_count")

            text_result = await session.call_tool(
                "transform_text", {"text": text, "operation": "word_count"}
            )
            print_json("tools/call 回應（transform_text）", {"result": text_result.content[0].text}, "green")

            # 再試一次反轉
            reverse_result = await session.call_tool(
                "transform_text", {"text": text, "operation": "reverse"}
            )
            print(f"\n   反轉結果：{reverse_result.content[0].text}")

            # ── Step 5: 呼叫 get_quote ───────────────────────────────────────
            print("\n\n🔧 Step 5: 呼叫 get_quote 工具")
            quote_result = await session.call_tool("get_quote", {"category": "programming"})
            print_json("tools/call 回應（get_quote）", {"result": quote_result.content[0].text}, "yellow")

    print("\n\n✅ 測試完成！")
    print("━" * 60)
    print("重點整理：")
    print("  1. MCP client 先 initialize，再 list_tools，最後 call_tool")
    print("  2. 每個工具呼叫都是獨立的 JSON-RPC 請求")
    print("  3. Claude 會根據工具的 description 決定什麼時候呼叫")
    print("  4. Server 和 Client 透過 stdio（標準輸入/輸出）通訊")


if __name__ == "__main__":
    asyncio.run(main())
