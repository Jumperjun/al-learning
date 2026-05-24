# 11 Files API

上傳一次，多次使用——不用每次請求都重新傳 PDF 或大型文件。

---

## 這個資料夾的範圍

「**把檔案上傳到 Anthropic，之後用 file_id 引用，不重複傳輸**」

| 檔案 | 內容 |
|------|------|
| `Files_API教學.md` | 上傳、引用、管理、刪除檔案 |
| `demo_files.py` | 上傳 PDF、多次查詢同一份文件 |

---

## 什麼時候用 Files API？

| 適合 | 說明 |
|------|------|
| 多次查詢同一份文件 | 上傳一次，用 file_id 引用，省流量和時間 |
| 大型 PDF（財報、手冊）| 不用每次 base64 編碼再傳 |
| 批次處理共用文件 | 一份文件 + 多個問題 |

---

## 限制

| 項目 | 限制 |
|------|------|
| 單檔最大 | 500 MB |
| 組織總空間 | 100 GB |
| 支援格式 | PDF、圖片、文字、資料集 |

---

## 快速開始

```bash
python demo_files.py --upload path/to/doc.pdf
python demo_files.py --demo pdf
```
