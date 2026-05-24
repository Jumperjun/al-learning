# 14 Agent Loop（自主代理人）

把前面所有技術整合起來——讓 AI 自主規劃並執行多步驟任務。

---

## 這個資料夾的範圍

「**Claude 不只回答問題，而是自主決定要用哪些工具、按什麼順序、重複幾次**」

| 檔案 | 內容 |
|------|------|
| `Agent_Loop教學.md` | ReAct 模式、狀態管理、錯誤恢復、安全限制 |
| `demo_research_agent.py` | 研究助理代理人（自主搜尋 + 摘要 + 報告）|

---

## 為什麼需要 Agent Loop？

單次 API 呼叫：「幫我分析這個 bug」→ 一個回答

Agent Loop：「幫我找到並修復這個 bug」→
1. 讀取錯誤訊息
2. 搜尋相關文件
3. 分析可能原因
4. 提出修復方案
5. 執行測試
6. 確認修復成功

---

## 快速開始

```bash
python demo_research_agent.py --topic "量子計算"
python demo_research_agent.py --topic "Rust 程式語言的優缺點"
```
