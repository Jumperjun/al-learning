# -*- coding: utf-8 -*-
"""
AI 設定示範

展示不同 AI 設定對輸出的影響：
- temperature 對創意的影響
- prompt caching 的成本節省
- streaming vs 一次性輸出
- extended thinking 的推理過程

執行方式：
    python demo_ai_settings.py
    python demo_ai_settings.py --demo temperature
    python demo_ai_settings.py --demo caching
    python demo_ai_settings.py --demo streaming
    python demo_ai_settings.py --demo thinking
"""

import sys
import time
import argparse
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

import anthropic
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / ".env")
client = anthropic.Anthropic()

QUESTION = "用一句話描述 Python 是什麼。"
COMPLEX_QUESTION = "一個新創公司的後端，應該選 PostgreSQL 還是 MongoDB？分析優缺點。"


# ── Demo 1：temperature 對輸出的影響 ───────────────────────────────────────────

def demo_temperature():
    print("=" * 60)
    print("Demo 1：temperature 對輸出的影響")
    print("=" * 60)
    print(f"問題：{QUESTION}\n")

    for temp in [0, 0.5, 1.0]:
        print(f"--- temperature = {temp} ---")
        response = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=100,
            temperature=temp,
            messages=[{"role": "user", "content": QUESTION}],
        )
        print(response.content[0].text)
        print()

    print("觀察：temperature=0 每次輸出幾乎一樣；temperature=1.0 每次不同。")
    print("程式碼生成用 0，創意寫作用 0.7~1.0。\n")


# ── Demo 2：Prompt Caching 成本節省 ────────────────────────────────────────────

def demo_caching():
    print("=" * 60)
    print("Demo 2：Prompt Caching（省錢關鍵）")
    print("=" * 60)

    long_system = """
你是一個資深的 Python 開發者助理，熟悉以下技術棧：
- Python 3.11+
- FastAPI、Django、Flask
- PostgreSQL、Redis、MongoDB
- Docker、Kubernetes
- AWS、GCP
- 測試框架：pytest、unittest
- 非同步：asyncio、aiohttp

你的職責包括：
1. 程式碼審查和建議
2. 架構設計諮詢
3. 除錯協助
4. 最佳實踐指導

回應規則：
- 使用繁體中文
- 程式碼範例要完整可執行
- 指出潛在的效能問題
- 考慮安全性
""".strip()

    messages_payload = [{"role": "user", "content": "Python 的 GIL 是什麼？"}]

    print("第一次呼叫（建立快取）...")
    t0 = time.time()
    r1 = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=200,
        system=[
            {
                "type": "text",
                "text": long_system,
                "cache_control": {"type": "ephemeral"},
            }
        ],
        messages=messages_payload,
    )
    t1 = time.time()

    print(f"  耗時：{t1-t0:.2f}s")
    print(f"  input tokens：{r1.usage.input_tokens}")
    print(f"  快取建立：{r1.usage.cache_creation_input_tokens} tokens")
    print(f"  快取命中：{r1.usage.cache_read_input_tokens} tokens")

    print("\n第二次呼叫（命中快取，省錢！）...")
    t2 = time.time()
    r2 = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=200,
        system=[
            {
                "type": "text",
                "text": long_system,
                "cache_control": {"type": "ephemeral"},
            }
        ],
        messages=[{"role": "user", "content": "什麼是 asyncio？"}],
    )
    t3 = time.time()

    print(f"  耗時：{t3-t2:.2f}s")
    print(f"  input tokens：{r2.usage.input_tokens}")
    print(f"  快取建立：{r2.usage.cache_creation_input_tokens} tokens")
    print(f"  快取命中：{r2.usage.cache_read_input_tokens} tokens")

    cached = r2.usage.cache_read_input_tokens
    if cached > 0:
        print(f"\n  快取命中 {cached} tokens，節省約 90% 成本！")
    else:
        print("\n  快取未命中（可能過了 5 分鐘 TTL）")

    print()


# ── Demo 3：Streaming 即時輸出 ─────────────────────────────────────────────────

def demo_streaming():
    print("=" * 60)
    print("Demo 3：Streaming vs 一次性輸出")
    print("=" * 60)
    print(f"問題：{COMPLEX_QUESTION}\n")

    print("--- 一次性輸出（等待中...）---")
    t0 = time.time()
    response = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=300,
        messages=[{"role": "user", "content": COMPLEX_QUESTION}],
    )
    t1 = time.time()
    print(response.content[0].text)
    print(f"\n（等了 {t1-t0:.2f} 秒才開始看到輸出）\n")

    print("--- Streaming 輸出（邊生成邊顯示）---")
    t2 = time.time()
    first_token_time = None

    with client.messages.stream(
        model="claude-haiku-4-5-20251001",
        max_tokens=300,
        messages=[{"role": "user", "content": COMPLEX_QUESTION}],
    ) as stream:
        for text in stream.text_stream:
            if first_token_time is None:
                first_token_time = time.time()
                print(f"（{first_token_time-t2:.2f} 秒後開始顯示）\n")
            print(text, end="", flush=True)

    print(f"\n\n觀察：Streaming 在 {first_token_time-t2:.2f}s 就開始顯示，體驗好很多。\n")


# ── Demo 4：Extended Thinking ──────────────────────────────────────────────────

def demo_thinking():
    print("=" * 60)
    print("Demo 4：Extended Thinking（深度推理）")
    print("=" * 60)

    question = "我有一個每天 10 萬次請求的 API，目前用 SQLite，需要換資料庫嗎？"
    print(f"問題：{question}\n")

    print("--- 沒有 Extended Thinking ---")
    r1 = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=500,
        messages=[{"role": "user", "content": question}],
    )
    print(r1.content[0].text)

    print("\n\n--- 有 Extended Thinking（budget_tokens=5000）---")
    r2 = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=8000,
        thinking={
            "type": "enabled",
            "budget_tokens": 5000,
        },
        messages=[{"role": "user", "content": question}],
    )

    for block in r2.content:
        if block.type == "thinking":
            preview = block.thinking[:200] + "..." if len(block.thinking) > 200 else block.thinking
            print(f"[Claude 的思考過程（前 200 字）]\n{preview}\n")
        elif block.type == "text":
            print(f"[最終回答]\n{block.text}")

    print("\n觀察：Extended Thinking 的回答通常更有結構、考慮更多面向。")
    print("適合用在：架構設計、複雜 bug 分析、重要決策。\n")


# ── 主程式 ─────────────────────────────────────────────────────────────────────

DEMOS = {
    "temperature": demo_temperature,
    "caching": demo_caching,
    "streaming": demo_streaming,
    "thinking": demo_thinking,
}


def main():
    parser = argparse.ArgumentParser(description="AI 設定示範")
    parser.add_argument(
        "--demo",
        choices=list(DEMOS.keys()),
        default=None,
        help=f"要執行的示範（{', '.join(DEMOS.keys())}）",
    )
    args = parser.parse_args()

    if args.demo:
        DEMOS[args.demo]()
    else:
        print("AI 設定示範程式")
        print("=" * 60)
        print("選擇要執行的示範：")
        for i, name in enumerate(DEMOS.keys(), 1):
            print(f"  {i}. {name}")
        print()

        choice = input("輸入編號（1-4）或直接 Enter 全部跑：").strip()

        if not choice:
            for demo_func in DEMOS.values():
                demo_func()
                input("\n按 Enter 繼續下一個示範...")
        elif choice.isdigit() and 1 <= int(choice) <= len(DEMOS):
            list(DEMOS.values())[int(choice) - 1]()
        else:
            print("無效輸入")


if __name__ == "__main__":
    main()
