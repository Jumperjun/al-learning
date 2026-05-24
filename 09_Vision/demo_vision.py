# -*- coding: utf-8 -*-
"""
Vision 示範

展示如何讓 Claude 分析圖片：
- 用 URL 傳送網路圖片
- 用 base64 傳送本地圖片
- 多圖片比較

執行方式：
    python demo_vision.py --demo url      # 用公開圖片 URL 示範
    python demo_vision.py --image <路徑>  # 分析本地圖片
"""

import sys
import base64
import argparse
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

import anthropic
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / ".env")
client = anthropic.Anthropic()


def analyze_from_url(url: str, question: str = "請描述這張圖片的內容") -> str:
    """用 URL 傳送圖片給 Claude 分析"""
    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1024,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "image",
                        "source": {"type": "url", "url": url}
                    },
                    {"type": "text", "text": question}
                ]
            }
        ]
    )
    return response.content[0].text


def analyze_from_file(image_path: str, question: str = "請描述這張圖片的內容") -> str:
    """用 base64 傳送本地圖片給 Claude 分析"""
    path = Path(image_path)
    if not path.exists():
        return f"錯誤：找不到檔案 {image_path}"

    suffix_to_mime = {
        ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
        ".png": "image/png", ".webp": "image/webp", ".gif": "image/gif"
    }
    media_type = suffix_to_mime.get(path.suffix.lower(), "image/png")

    with open(path, "rb") as f:
        image_data = base64.standard_b64encode(f.read()).decode("utf-8")

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1024,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "image",
                        "source": {"type": "base64", "media_type": media_type, "data": image_data}
                    },
                    {"type": "text", "text": question}
                ]
            }
        ]
    )
    return response.content[0].text


def demo_url():
    """用公開圖片示範 Vision"""
    print("=" * 60)
    print("Demo：Vision - 分析網路圖片")
    print("=" * 60)

    # 用 Anthropic 官方文件的示範圖片
    url = "https://upload.wikimedia.org/wikipedia/commons/thumb/4/47/PNG_transparency_demonstration_1.png/280px-PNG_transparency_demonstration_1.png"

    questions = [
        "這張圖片裡有什麼？",
        "請描述圖片中的顏色和形狀",
    ]

    for q in questions:
        print(f"\n問：{q}")
        print(f"答：{analyze_from_url(url, q)}")


def main():
    parser = argparse.ArgumentParser(description="Vision 示範")
    parser.add_argument("--demo", choices=["url"], default=None)
    parser.add_argument("--image", type=str, default=None, help="本地圖片路徑")
    parser.add_argument("--question", type=str, default="請描述這張圖片的內容", help="要問的問題")
    args = parser.parse_args()

    if args.image:
        print(f"分析圖片：{args.image}")
        print(f"問題：{args.question}")
        print(f"答：{analyze_from_file(args.image, args.question)}")
    elif args.demo == "url":
        demo_url()
    else:
        demo_url()


if __name__ == "__main__":
    main()
