# Vector Database 完整教學

Vector Database（向量資料庫）專門儲存和搜尋 embedding 向量。
比 numpy 暴力搜尋快上千倍，適合超過 1 萬筆以上的資料。

---

## 主流選項比較

| 資料庫 | 部署方式 | 適合場景 | 特色 |
|--------|---------|---------|------|
| **ChromaDB** | 本地 / 雲端 | 學習、小型專案 | 零設定，Python 原生 |
| **pgvector** | PostgreSQL 擴充 | 已有 PostgreSQL 的團隊 | 不用學新工具 |
| **Pinecone** | 雲端 SaaS | 生產環境 | 全託管，免維護 |
| **Weaviate** | 自架 / 雲端 | 大型企業 | 多模態支援 |
| **Qdrant** | 自架 / 雲端 | 高效能需求 | Rust 寫的，極快 |

---

## 一、ChromaDB（推薦入門）

```bash
pip install chromadb
```

### 基本操作

```python
import chromadb

# 本地持久化
chroma = chromadb.PersistentClient(path="./chroma_db")

# 建立 collection（類似資料表）
collection = chroma.get_or_create_collection(
    name="my_docs",
    metadata={"hnsw:space": "cosine"}  # 使用餘弦相似度
)

# 新增文件（ChromaDB 可以自動幫你做 embedding）
collection.add(
    documents=["Spring Boot 的啟動流程說明", "React useEffect 的使用方式"],
    metadatas=[{"source": "java_doc"}, {"source": "react_doc"}],
    ids=["doc_1", "doc_2"]
)

# 語意搜尋
results = collection.query(
    query_texts=["如何初始化後端服務"],
    n_results=3
)

for doc, meta, dist in zip(
    results["documents"][0],
    results["metadatas"][0],
    results["distances"][0]
):
    print(f"[距離 {dist:.3f}] [{meta['source']}] {doc[:100]}")
```

### 帶 Metadata 的過濾搜尋

```python
# 只搜 Java 相關文件
results = collection.query(
    query_texts=["如何處理例外"],
    n_results=5,
    where={"source": "java_doc"}   # metadata 過濾
)

# 更新
collection.update(
    ids=["doc_1"],
    documents=["Spring Boot 啟動流程（更新版）"]
)

# 刪除
collection.delete(ids=["doc_1"])

# 查詢總數
print(collection.count())
```

---

## 二、pgvector（PostgreSQL 擴充）

已有 PostgreSQL 的後端專案首選，不用引入新的資料庫。

```sql
-- 開啟 pgvector 擴充
CREATE EXTENSION IF NOT EXISTS vector;

-- 建立帶向量欄位的資料表
CREATE TABLE documents (
    id SERIAL PRIMARY KEY,
    content TEXT NOT NULL,
    source VARCHAR(255),
    embedding vector(1536),    -- 維度要配合你的 embedding 模型
    created_at TIMESTAMP DEFAULT NOW()
);

-- 建立 IVFFlat 索引（大量資料時加速搜尋）
CREATE INDEX ON documents USING ivfflat (embedding vector_cosine_ops)
    WITH (lists = 100);
```

```python
# pip install psycopg2-binary pgvector
import psycopg2
from pgvector.psycopg2 import register_vector
import numpy as np

conn = psycopg2.connect("postgresql://user:pass@localhost/mydb")
register_vector(conn)
cur = conn.cursor()

# 插入文件和向量
def insert_document(content: str, source: str, embedding: list[float]):
    cur.execute(
        "INSERT INTO documents (content, source, embedding) VALUES (%s, %s, %s)",
        (content, source, np.array(embedding))
    )
    conn.commit()

# 語意搜尋（餘弦相似度）
def search_similar(query_embedding: list[float], top_k: int = 5):
    cur.execute(
        """SELECT content, source, 1 - (embedding <=> %s) AS similarity
           FROM documents
           ORDER BY embedding <=> %s
           LIMIT %s""",
        (np.array(query_embedding), np.array(query_embedding), top_k)
    )
    return cur.fetchall()

# 帶 metadata 過濾
def search_by_source(query_embedding: list[float], source: str):
    cur.execute(
        """SELECT content, 1 - (embedding <=> %s) AS similarity
           FROM documents
           WHERE source = %s
           ORDER BY embedding <=> %s
           LIMIT 5""",
        (np.array(query_embedding), source, np.array(query_embedding))
    )
    return cur.fetchall()
```

---

## 三、Pinecone（雲端，生產環境）

```bash
pip install pinecone
```

```python
from pinecone import Pinecone, ServerlessSpec

pc = Pinecone(api_key="your-pinecone-key")

# 建立 index
pc.create_index(
    name="my-docs",
    dimension=1536,           # 配合 embedding 模型的維度
    metric="cosine",
    spec=ServerlessSpec(cloud="aws", region="us-east-1")
)

index = pc.Index("my-docs")

# 批次插入（建議每批 100 筆）
vectors = [
    {"id": "doc_1", "values": embedding_1, "metadata": {"source": "java", "text": "..."}},
    {"id": "doc_2", "values": embedding_2, "metadata": {"source": "react", "text": "..."}},
]
index.upsert(vectors=vectors)

# 搜尋
results = index.query(
    vector=query_embedding,
    top_k=5,
    include_metadata=True,
    filter={"source": {"$eq": "java"}}  # metadata 過濾
)

for match in results["matches"]:
    print(f"[{match['score']:.3f}] {match['metadata']['text'][:100]}")
```

---

## 四、選擇指南

```
你是哪個情境？
│
├── 學習 / 個人專案 → ChromaDB（本地）
│
├── 已有 PostgreSQL → pgvector
│
├── 需要生產環境、不想管基礎設施 → Pinecone
│
├── 需要混合搜尋（keyword + vector）→ Weaviate / Elasticsearch
│
└── 最高效能需求 → Qdrant
```

---

## 五、實作重點

### 選擇正確的相似度指標

| 指標 | 說明 | 何時用 |
|------|------|--------|
| `cosine` | 方向相似度（最常用）| 文字語意搜尋 |
| `dotproduct` | 點積（需要歸一化向量）| 推薦系統 |
| `euclidean` | 歐氏距離 | 數值特徵搜尋 |

### 索引類型

| 索引 | 速度 | 精確度 | 適合資料量 |
|------|------|--------|-----------|
| `Flat`（暴力）| 慢 | 100% | < 10萬 |
| `IVFFlat` | 快 | ~95% | 10萬 - 1000萬 |
| `HNSW` | 最快 | ~98% | 任意規模（推薦）|

---

## 動手練習

1. 用 ChromaDB 建立本地向量儲存，索引這個專案的 `.md` 檔案
2. 搜尋「如何處理 token 超限」，看看找到什麼
3. 試著加入 metadata（`category`、`chapter`），然後只搜尋特定章節
