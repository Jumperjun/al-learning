# Citations API 完整教學

Citations API 讓 Claude 在回答時，標記每個說法的來源文件和位置。
防止 AI 捏造資訊，讓回答有依據、可驗證。

---

## 為什麼需要 Citations？

```
沒有 Citations：「Spring Boot 的啟動時間大約是 2-3 秒」
              → 你不知道這是哪裡來的，是不是真的

有 Citations：「Spring Boot 的啟動時間大約是 2-3 秒 [來源: 第2頁, 第3行]」
             → 你可以回頭確認原文
```

特別適合：
- 法律文件分析（每個說法都要有依據）
- 醫療資訊查詢（不能亂說）
- 知識庫問答（使用者要知道資訊來源）
- 合規審查（監管文件的解讀）

---

## 一、基本使用

```python
import anthropic

client = anthropic.Anthropic()

def ask_with_citations(question: str, documents: list[dict]) -> dict:
    """問問題，回答要帶引用來源"""
    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1024,
        messages=[{
            "role": "user",
            "content": [
                # 先放文件
                *[
                    {
                        "type": "document",
                        "source": {
                            "type": "text",
                            "media_type": "text/plain",
                            "data": doc["content"]
                        },
                        "title": doc["title"],
                        "citations": {"enabled": True}   # 啟用引用
                    }
                    for doc in documents
                ],
                # 再放問題
                {"type": "text", "text": question}
            ]
        }]
    )

    # 解析回答和引用
    # ⚠️ 注意：citations 不是獨立的 block type，
    # 而是嵌在每個 text block 的 .citations 屬性裡
    answer_parts = []
    citations = []

    for block in response.content:
        if block.type == "text":
            answer_parts.append(block.text)
            # 每個 text block 可能帶有 citations 列表
            if hasattr(block, "citations") and block.citations:
                for citation in block.citations:
                    citations.append({
                        "text": citation.cited_text,    # 不計入 output token
                        "document_title": citation.document_title,
                        "document_index": citation.document_index,
                        # 純文字文件 → char index；PDF → page number
                        "start_char": getattr(citation, "start_char_index", None),
                        "end_char": getattr(citation, "end_char_index", None),
                        "start_page": getattr(citation, "start_page_number", None),
                        "end_page": getattr(citation, "end_page_number", None),
                    })

    return {
        "answer": "".join(answer_parts),
        "citations": citations
    }
```

---

## 二、文字文件引用

```python
docs = [
    {
        "title": "Spring Boot 官方文件",
        "content": """Spring Boot 提供了自動配置功能，能夠根據 classpath 中的依賴自動配置應用程式。
啟動時間通常在 2-5 秒之間，取決於應用程式的複雜度。
生產環境建議使用 AOT（Ahead-of-Time）編譯來大幅縮短啟動時間。"""
    },
    {
        "title": "效能優化指南",
        "content": """資料庫連線池的大小建議設定為 CPU 核心數 × 2 + 有效磁碟主軸數。
過大的連線池反而會降低效能，因為資料庫需要管理大量的連線。"""
    }
]

result = ask_with_citations(
    question="Spring Boot 的啟動時間大概是多少？如何優化？",
    documents=docs
)

print("=== 回答 ===")
print(result["answer"])

print("\n=== 引用來源 ===")
for i, citation in enumerate(result["citations"], 1):
    print(f"{i}. [{citation['document_title']}]")
    print(f"   引用：「{citation['text'][:100]}...」")
```

---

## 三、PDF 文件引用（搭配 Files API）

```python
# 先上傳 PDF
with open("company_policy.pdf", "rb") as f:
    file_obj = client.beta.files.upload(
        file=("company_policy.pdf", f, "application/pdf")
    )

# 用 file_id 做引用查詢
response = client.messages.create(
    model="claude-sonnet-4-6",
    max_tokens=1024,
    messages=[{
        "role": "user",
        "content": [
            {
                "type": "document",
                "source": {
                    "type": "file",
                    "file_id": file_obj.id    # 使用 Files API 上傳的 file
                },
                "title": "公司政策文件",
                "citations": {"enabled": True}
            },
            {"type": "text", "text": "員工可以申請幾天的年假？"}
        ]
    }],
    betas=["files-api-2025-04-14"]
)
```

---

## 四、整合到知識庫問答

```python
class CitationRAG:
    """帶引用的 RAG 系統"""

    def __init__(self, documents: list[dict]):
        """documents: [{"title": str, "content": str, "metadata": dict}]"""
        self.documents = documents

    def query(self, question: str, top_k: int = 3) -> dict:
        # 簡化：實際應用要用向量搜尋找相關文件
        # 這裡送所有文件（小型知識庫適用）
        relevant_docs = self.documents[:top_k]

        result = ask_with_citations(question, relevant_docs)

        # 格式化輸出
        formatted_citations = []
        for c in result["citations"]:
            formatted_citations.append(
                f"來源：《{c['document_title']}》— 「{c['text'][:80]}...」"
            )

        return {
            "answer": result["answer"],
            "references": formatted_citations,
            "has_citations": len(formatted_citations) > 0
        }

# 使用
kb = CitationRAG([
    {"title": "Spring Boot 文件", "content": spring_boot_doc},
    {"title": "React 教學", "content": react_doc},
    {"title": "公司開發規範", "content": company_standards},
])

result = kb.query("如何在 Spring Boot 設定 CORS？")
print(result["answer"])
print("\n參考來源：")
for ref in result["references"]:
    print(f"  • {ref}")
```

---

## 五、顯示引用 UI（React 元件概念）

```tsx
// CitedAnswer.tsx
interface Citation {
  text: string;
  documentTitle: string;
}

interface CitedAnswerProps {
  answer: string;
  citations: Citation[];
}

const CitedAnswer: React.FC<CitedAnswerProps> = ({ answer, citations }) => {
  return (
    <div>
      <div className="answer">{answer}</div>

      {citations.length > 0 && (
        <div className="citations">
          <h4>📚 引用來源</h4>
          {citations.map((c, i) => (
            <div key={i} className="citation-item">
              <span className="doc-title">[{c.documentTitle}]</span>
              <blockquote>{c.text}</blockquote>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
```

---

## 六、Citations 的限制

| 限制 | 說明 |
|------|------|
| **只引用提供的文件** | 不能引用 Claude 的訓練知識 |
| **文件長度** | 超長文件可能不是每句話都能引用 |
| **引用精確度** | Claude 有時引用的段落比實際使用的略長 |
| **費用** | 啟用 Citations 不額外收費，但文件本身消耗 token |

---

## 動手練習

1. 把這個專案的教學文件做成知識庫，問「如何設定 Hooks？」並看引用來源
2. 上傳一份真實的技術規格 PDF，用 Citations 讓 Claude 回答問題
3. 比較有 Citations vs 沒有 Citations 的回答，哪個更可信？
