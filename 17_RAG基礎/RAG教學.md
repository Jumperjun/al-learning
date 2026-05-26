# RAG 完整教學（Retrieval-Augmented Generation）

RAG 讓 LLM 回答你自己的私有資料——公司文件、產品手冊、資料庫紀錄。
不需要 fine-tune 模型，只需要在每次問問題時，自動找出相關內容一起送給 Claude。

---

## 核心概念

```
問題 ──▶ 向量搜尋（找出最相關的文件片段）
         ──▶ 把片段 + 問題一起送給 Claude
              ──▶ Claude 根據文件回答（不憑空捏造）
```

沒有 RAG：Claude 只能靠訓練資料回答，不知道你公司的事。
有 RAG：Claude 能讀你的規格書、Jira tickets、README，給出精確答案。

---

## 四個步驟

### 步驟 1：切割文件（Chunking）

把大文件切成小片段（chunk），讓搜尋更精確：

```python
def chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> list[str]:
    """把長文字切成有重疊的小片段"""
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start += chunk_size - overlap   # overlap 保留上下文連貫性
    return chunks
```

**常見策略：**
| 策略 | 適用場景 |
|------|---------|
| Fixed-size（固定字元數）| 一般文字 |
| Sentence-based（按句子）| 對話紀錄、新聞 |
| Markdown-aware（按標題）| 技術文件、README |
| Semantic（語意分段）| 需要高精準度時 |

---

### 步驟 2：建立 Embedding（向量化）

把每個 chunk 轉成向量（一串數字），方便做相似度搜尋：

```python
import anthropic

client = anthropic.Anthropic()

def get_embedding(text: str) -> list[float]:
    """用 Voyage AI 取得 embedding（Anthropic 官方推薦）"""
    # Anthropic 使用 Voyage AI 做 embedding
    # pip install voyageai
    import voyageai
    vo = voyageai.Client()
    result = vo.embed([text], model="voyage-4", input_type="document")
    return result.embeddings[0]

# 也可以用 OpenAI embedding（相容大多數 vector DB）
# from openai import OpenAI
# openai_client = OpenAI()
# response = openai_client.embeddings.create(input=text, model="text-embedding-3-small")
# return response.data[0].embedding
```

---

### 步驟 3：儲存到 Vector Database

把 embedding 存進向量資料庫，之後可以做語意搜尋：

```python
# 使用 ChromaDB（本地，零設定）
import chromadb

chroma = chromadb.Client()
collection = chroma.create_collection("my_docs")

# 批次加入
documents = ["Spring Boot 的啟動流程...", "React Hook 的規則..."]
embeddings = [get_embedding(doc) for doc in documents]

collection.add(
    documents=documents,
    embeddings=embeddings,
    ids=[f"doc_{i}" for i in range(len(documents))]
)
```

---

### 步驟 4：搜尋 + 送給 Claude

```python
def rag_query(question: str, top_k: int = 3) -> str:
    """RAG 完整流程：搜尋相關文件 → 讓 Claude 回答"""
    # 1. 把問題也向量化
    question_embedding = get_embedding(question)

    # 2. 搜尋最相似的文件片段
    results = collection.query(
        query_embeddings=[question_embedding],
        n_results=top_k
    )
    relevant_chunks = results["documents"][0]

    # 3. 組合 context
    context = "\n\n---\n\n".join(relevant_chunks)

    # 4. 送給 Claude
    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1024,
        system="你是公司內部知識庫助理。只根據提供的文件回答，如果文件中沒有相關資訊，請說「文件中找不到相關資訊」。",
        messages=[{
            "role": "user",
            "content": f"""參考文件：
<documents>
{context}
</documents>

問題：{question}"""
        }]
    )

    return response.content[0].text
```

---

## 完整範例：技術文件問答系統

```python
# -*- coding: utf-8 -*-
import anthropic
import chromadb
from pathlib import Path

client = anthropic.Anthropic()
chroma = chromadb.Client()
collection = chroma.get_or_create_collection("tech_docs")

def load_markdown_files(folder: str):
    """載入資料夾裡的所有 .md 檔案"""
    docs = []
    for md_file in Path(folder).glob("**/*.md"):
        text = md_file.read_text(encoding="utf-8")
        # 按標題切分
        sections = text.split("\n## ")
        for i, section in enumerate(sections):
            if len(section.strip()) > 100:  # 過濾太短的片段
                docs.append({
                    "text": section[:800],
                    "source": f"{md_file.name}#{i}"
                })
    return docs

def build_index(folder: str):
    """建立文件索引"""
    docs = load_markdown_files(folder)
    print(f"載入 {len(docs)} 個文件片段")

    for i, doc in enumerate(docs):
        # 簡化：直接用文字（實際應用要加 embedding）
        collection.add(
            documents=[doc["text"]],
            metadatas=[{"source": doc["source"]}],
            ids=[f"doc_{i}"]
        )
    print("索引建立完成")

# 使用
if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8")

    build_index(".")  # 索引當前資料夾的 md 檔

    while True:
        q = input("\n問題（Enter 離開）：").strip()
        if not q:
            break
        answer = rag_query(q)
        print(f"\n答案：{answer}")
```

---

## RAG 品質提升技巧

| 問題 | 症狀 | 解法 |
|------|------|------|
| Chunk 太小 | 答案缺乏上下文 | 增加 chunk_size，加 overlap |
| 搜尋到錯誤片段 | 回答驢唇不對馬嘴 | 改用 reranker（二次排名）|
| 文件更新但答案舊 | 回答過時資訊 | 建立增量更新機制 |
| 回答超出文件範圍 | Claude 自己編答案 | System prompt 強調「只根據文件回答」|

---

## RAG vs Fine-tuning

| | RAG | Fine-tuning |
|-|-----|-------------|
| **資料更新** | 即時（重新索引）| 需要重新訓練 |
| **成本** | 低（只有搜尋費用）| 高（訓練費用）|
| **準確度** | 取決於搜尋品質 | 取決於訓練資料品質 |
| **適合場景** | 知識庫問答、文件查詢 | 特定語氣/格式、領域術語 |

> 一般先試 RAG，效果不好再考慮 fine-tuning。

---

## 動手練習

1. 把這個專案所有的 `.md` 教學檔案建成索引
2. 問「MCP 是什麼？」，看看 RAG 能否找到正確答案
3. 故意問一個文件裡沒有的問題，確認 Claude 會說「找不到」
