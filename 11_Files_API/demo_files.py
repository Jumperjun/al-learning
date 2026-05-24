# -*- coding: utf-8 -*-
"""
Files API 示範

展示檔案上傳與重複使用：
- 上傳文字檔案
- 用 file_id 多次查詢
- 列出和刪除檔案

執行方式：
    python demo_files.py --demo basic     # 基本示範（上傳 + 查詢 + 刪除）
    python demo_files.py --upload <路徑>  # 上傳指定檔案並查詢
"""

import sys
import argparse
import tempfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

import anthropic
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / ".env")
client = anthropic.Anthropic()

BETA_HEADER = ["files-api-2025-04-14"]


def upload_file(file_path: str) -> str:
    """上傳檔案，回傳 file_id"""
    path = Path(file_path)
    suffix_to_mime = {
        ".pdf": "application/pdf",
        ".txt": "text/plain",
        ".csv": "text/csv",
        ".png": "image/png",
        ".jpg": "image/jpeg",
    }
    media_type = suffix_to_mime.get(path.suffix.lower(), "text/plain")

    with open(path, "rb") as f:
        file_obj = client.beta.files.upload(
            file=(path.name, f, media_type),
        )
    print(f"上傳成功：{path.name} → file_id: {file_obj.id}")
    return file_obj.id


def query_file(file_id: str, question: str) -> str:
    """用 file_id 查詢文件"""
    response = client.beta.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=512,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "document",
                        "source": {"type": "file", "file_id": file_id}
                    },
                    {"type": "text", "text": question}
                ]
            }
        ],
        betas=BETA_HEADER
    )
    return response.content[0].text


def list_files():
    """列出所有上傳的檔案"""
    files = client.beta.files.list()
    if not files.data:
        print("目前沒有上傳的檔案")
        return
    print(f"共 {len(files.data)} 個檔案：")
    for f in files.data:
        print(f"  {f.id} | {f.filename} | {f.size:,} bytes")


def demo_basic():
    """基本示範：建立暫存文件、上傳、多次查詢、刪除"""
    print("=" * 60)
    print("Demo：Files API 基本示範")
    print("=" * 60)

    # 建立示範文件
    sample_content = """
# Python 最佳實踐指南

## 1. 命名規範
- 變數和函數：小寫底線（snake_case）
- 類別：大寫駝峰（PascalCase）
- 常數：全大寫底線（UPPER_CASE）

## 2. 錯誤處理
- 使用具體的例外類型，避免 bare except
- 用 contextlib 管理資源
- 記錄錯誤日誌

## 3. 效能優化
- 用 list comprehension 代替迴圈建立清單
- 大量字串拼接用 join()
- 考慮使用 __slots__ 減少記憶體

## 4. 測試
- 每個函數寫對應的單元測試
- 測試邊界條件和例外情況
- 用 fixture 共用測試資料
""".strip()

    # 建立暫存檔
    with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False,
                                      encoding="utf-8") as tmp:
        tmp.write(sample_content)
        tmp_path = tmp.name

    # 上傳
    file_id = upload_file(tmp_path)
    Path(tmp_path).unlink()  # 刪除本地暫存檔

    # 多次查詢同一份文件（只傳 file_id，不重傳文件）
    questions = [
        "這份指南有哪些主要章節？",
        "關於命名規範有什麼建議？",
        "如何優化 Python 效能？",
    ]

    print("\n對同一份文件問不同問題（每次只傳 file_id）：")
    for q in questions:
        print(f"\n問：{q}")
        print(f"答：{query_file(file_id, q)}")

    # 刪除檔案
    client.beta.files.delete(file_id)
    print(f"\n已刪除 {file_id}")


def main():
    parser = argparse.ArgumentParser(description="Files API 示範")
    parser.add_argument("--demo", choices=["basic"], default="basic")
    parser.add_argument("--upload", type=str, help="上傳指定檔案")
    parser.add_argument("--list", action="store_true", help="列出所有檔案")
    args = parser.parse_args()

    if args.list:
        list_files()
    elif args.upload:
        file_id = upload_file(args.upload)
        q = input("要問什麼問題？ ")
        print(query_file(file_id, q))
    else:
        demo_basic()


if __name__ == "__main__":
    main()
