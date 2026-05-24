# 09 Vision（圖片分析）

讓 Claude 看懂圖片：分析內容、讀取文字、理解圖表、審查截圖。

---

## 這個資料夾的範圍

「**把圖片傳給 Claude，讓它用視覺理解回答問題**」

| 檔案 | 內容 |
|------|------|
| `Vision教學.md` | 圖片傳送方式、格式限制、base64 vs URL |
| `demo_vision.py` | 分析圖表、OCR、程式碼截圖辨識 |

---

## 支援格式

| 格式 | MIME Type |
|------|-----------|
| JPEG | `image/jpeg` |
| PNG | `image/png` |
| GIF | `image/gif`（靜態） |
| WebP | `image/webp` |
| PDF | `application/pdf`（需 Files API 或 base64）|

---

## 快速開始

```bash
python demo_vision.py --image path/to/image.png
python demo_vision.py --demo chart
python demo_vision.py --demo screenshot
```
