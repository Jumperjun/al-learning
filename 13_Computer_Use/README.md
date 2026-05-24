# 13 Computer Use（桌面自動化）

讓 Claude 控制電腦——截圖、移動滑鼠、打字、點擊，自動完成桌面任務。

---

## ⚠️ 安全警告

Computer Use 讓 AI 直接控制你的電腦。
**務必在隔離環境（虛擬機、容器）中測試，不要在有重要資料的主機上執行。**

---

## 這個資料夾的範圍

「**Claude 看螢幕截圖，然後決定要點哪裡、打什麼字**」

| 檔案 | 內容 |
|------|------|
| `Computer_Use教學.md` | 動作類型、Agent Loop、安全注意事項 |
| `demo_computer_use.py` | 基本示範（模擬模式，不實際控制） |

---

## 支援的動作（15 種）

`screenshot`、`mouse_move`、`left_click`、`right_click`、`double_click`、
`left_click_drag`、`scroll`、`key`、`type`、`hold_key`、`wait`、
`zoom_in`、`zoom_out`、`cursor_position`、`middle_click`

---

## 快速開始

```bash
python demo_computer_use.py --demo simulate   # 模擬模式（不控制電腦）
```

> 實際控制電腦需要安裝 `pyautogui` 並在信任的環境中執行。
