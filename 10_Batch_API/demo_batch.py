# -*- coding: utf-8 -*-
"""
Batch API 示範

展示非同步批次處理：
- sentiment：批次情感分析（省 50% 費用）
- summary：批次文章摘要

執行方式：
    python demo_batch.py --demo sentiment
    python demo_batch.py --demo summary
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


SAMPLE_REVIEWS = [
    "這個產品超級好用，完全符合我的需求！強力推薦。",
    "品質很差，收到的時候就壞了，客服也不處理，非常失望。",
    "還可以啦，沒有特別驚豔，但也不差，價格合理。",
    "包裝精美，送貨很快，產品本身也很不錯！",
    "跟描述不符，尺寸偏小，有點後悔買。",
]

SAMPLE_ARTICLES = [
    "人工智慧近年來快速發展，從自然語言處理到電腦視覺，已在各行各業帶來革命性改變。特別是大型語言模型的崛起，讓機器能夠進行複雜的推理和創作，對教育、醫療、法律等領域產生深遠影響。",
    "氣候變遷是當前最迫切的全球挑戰之一。海平面上升、極端天氣頻繁、生物多樣性喪失，這些問題相互交織，需要各國政府、企業和個人共同採取行動。再生能源的發展和碳排放的減少是關鍵解方。",
    "台灣的半導體產業在全球供應鏈中佔有舉足輕重的地位。台積電等企業的技術實力，使台灣成為全球晶片生產的核心。然而，地緣政治風險和市場競爭也帶來不小的挑戰。",
]


def create_sentiment_batch():
    """建立情感分析 batch"""
    requests = []
    for i, review in enumerate(SAMPLE_REVIEWS):
        requests.append({
            "custom_id": f"review-{i}",
            "params": anthropic.types.message_create_params.MessageCreateParamsNonStreaming(
                model="claude-haiku-4-5-20251001",
                max_tokens=50,
                system=[{
                    "type": "text",
                    "text": "你是情感分析專家。只回答「正面」、「負面」或「中性」，不要說其他的。",
                    "cache_control": {"type": "ephemeral"}
                }],
                messages=[{"role": "user", "content": f"分析這則評論的情感：\n{review}"}]
            )
        })
    return client.messages.batches.create(requests=requests)


def create_summary_batch():
    """建立摘要 batch"""
    requests = []
    for i, article in enumerate(SAMPLE_ARTICLES):
        requests.append({
            "custom_id": f"article-{i}",
            "params": anthropic.types.message_create_params.MessageCreateParamsNonStreaming(
                model="claude-haiku-4-5-20251001",
                max_tokens=100,
                messages=[{"role": "user", "content": f"用一句話摘要以下文章：\n\n{article}"}]
            )
        })
    return client.messages.batches.create(requests=requests)


def wait_and_show_results(batch_id: str, original_data: list, data_label: str):
    """等待 batch 完成並顯示結果"""
    print(f"\nBatch ID: {batch_id}")
    print("等待處理中（每 5 秒輪詢一次）...")

    while True:
        batch = client.messages.batches.retrieve(batch_id)
        counts = batch.request_counts
        print(f"  狀態：{batch.processing_status} | 成功：{counts.succeeded} | 失敗：{counts.errored} | 處理中：{counts.processing}")

        if batch.processing_status == "ended":
            break
        time.sleep(5)

    print(f"\n結果：")
    results = {r.custom_id: r for r in client.messages.batches.results(batch_id)}

    for i, item in enumerate(original_data):
        custom_id = f"{data_label}-{i}"
        result = results.get(custom_id)
        if result and result.result.type == "succeeded":
            answer = result.result.message.content[0].text.strip()
            print(f"  [{i}] 輸入：{item[:40]}...")
            print(f"       輸出：{answer}")
        else:
            print(f"  [{i}] 失敗")


def demo_sentiment():
    print("=" * 60)
    print("Demo：Batch API - 批次情感分析")
    print("=" * 60)
    print(f"送出 {len(SAMPLE_REVIEWS)} 個評論，省 50% 費用\n")

    batch = create_sentiment_batch()
    wait_and_show_results(batch.id, SAMPLE_REVIEWS, "review")


def demo_summary():
    print("=" * 60)
    print("Demo：Batch API - 批次文章摘要")
    print("=" * 60)
    print(f"送出 {len(SAMPLE_ARTICLES)} 篇文章\n")

    batch = create_summary_batch()
    wait_and_show_results(batch.id, SAMPLE_ARTICLES, "article")


DEMOS = {"sentiment": demo_sentiment, "summary": demo_summary}


def main():
    parser = argparse.ArgumentParser(description="Batch API 示範")
    parser.add_argument("--demo", choices=list(DEMOS.keys()), default="sentiment")
    args = parser.parse_args()
    DEMOS[args.demo]()


if __name__ == "__main__":
    main()
