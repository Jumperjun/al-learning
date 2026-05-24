# -*- coding: utf-8 -*-
"""
Computer Use 示範（模擬模式）

展示 Computer Use 的 Agent Loop 結構，不實際控制電腦。
真正執行需要安裝 pyautogui 並在安全的隔離環境中。

執行方式：
    python demo_computer_use.py --demo simulate
"""

import sys
import argparse
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

import anthropic
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / ".env")
client = anthropic.Anthropic()


def demo_simulate():
    """
    模擬 Computer Use 的回應結構（不實際截圖或控制電腦）。
    讓你看到 Claude 會回傳什麼格式的動作。
    """
    print("=" * 60)
    print("Demo：Computer Use 結構示範（模擬模式）")
    print("=" * 60)
    print("注意：這個示範只展示 Claude 的回應結構，不實際控制電腦。\n")

    # 用一張假的「截圖」（1x1 透明 PNG）
    FAKE_SCREENSHOT = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="

    tools = [
        {
            "type": "computer_20250124",
            "name": "computer",
            "display_width_px": 1920,
            "display_height_px": 1080,
        }
    ]

    messages = [
        {
            "role": "user",
            "content": [
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "image/png",
                        "data": FAKE_SCREENSHOT
                    }
                },
                {
                    "type": "text",
                    "text": "請說明你接下來會如何操作電腦來打開記事本並輸入 'Hello World'。（這是模擬模式，請描述動作但不要真的執行）"
                }
            ]
        }
    ]

    print("送出請求...")
    try:
        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=1024,
            tools=tools,
            messages=messages,
            betas=["computer-use-2025-01-24"]
        )

        print(f"\nstop_reason: {response.stop_reason}")
        print("\nClaude 的回應：")
        for block in response.content:
            if block.type == "text":
                print(f"[文字] {block.text}")
            elif block.type == "tool_use":
                print(f"[工具呼叫] {block.name}")
                print(f"  動作：{block.input}")

    except anthropic.BadRequestError as e:
        print(f"注意：模擬截圖觸發錯誤（正常）：{e}")
        print("\n實際使用時，截圖要是真實的螢幕畫面。")
        print("\nComputer Use Agent Loop 結構：")
        print("1. 截圖 → 傳給 Claude")
        print("2. Claude 回傳動作（click、type、scroll...）")
        print("3. 執行動作")
        print("4. 新截圖 → 傳給 Claude")
        print("5. 重複直到任務完成")

    print("\n" + "=" * 60)
    print("完整實作請參考 Computer_Use教學.md 的 computer_use_loop() 函數")
    print("執行前請先設置好隔離環境（虛擬機）")


def main():
    parser = argparse.ArgumentParser(description="Computer Use 示範")
    parser.add_argument("--demo", choices=["simulate"], default="simulate")
    args = parser.parse_args()

    if args.demo == "simulate":
        demo_simulate()


if __name__ == "__main__":
    main()
