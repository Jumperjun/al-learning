# Embeddings 與向量搜尋完整教學

Embedding 是把「文字」轉成「一串數字（向量）」的技術。
語意相近的文字，轉出來的向量也會相近。這讓電腦能做「語意搜尋」而不只是關鍵字比對。

---

## 為什麼需要 Embedding？

| 搜尋方式 | 問「如何提升效能」 | 問「怎麼讓程式跑更快」 |
|---------|-----------------|---------------------|
| 關鍵字搜尋 | 找到「效能」相關文章 | **找不到**（詞不一樣）|
| 語意搜尋（Embedding）| 找到「效能」相關文章 | **也找得到**（語意一樣）|

---

## 一、取得 Embedding

### 方式 1：Voyage AI（Anthropic 官方推薦）

```python
# pip install voyageai
import voyageai

vo = voyageai.Client()  # 自動讀取 VOYAGE_API_KEY 環境變數

# 單筆（查詢向量）
result = vo.embed(["Spring Boot 的啟動流程"], model="voyage-4", input_type="query")
vector = result.embeddings[0]   # 長度 1024 的 float 清單

# 批次存入資料庫（文件向量）
texts = ["文件一", "文件二", "文件三"]
result = vo.embed(texts, model="voyage-4", input_type="document")
vectors = result.embeddings    # list of lists

# input_type 說明：
# "query"    → 搜尋時用（查詢句）
# "document" → 存入 DB 時用（被搜尋的文件）
# None       → 不指定，通用但效果略差
```

**Voyage 模型選擇（2026）：**
| 模型 | 維度 | 適合場景 |
|------|------|---------|
| `voyage-4-large` | 1024 | 最高品質（推薦）|
| `voyage-4` | 1024 | 一般用途、均衡 |
| `voyage-4-lite` | 512 | 低成本、大量文件 |
| `voyage-code-3` | 1024 | **程式碼** 搜尋 |
| `voyage-finance-2` | 1024 | 金融文件 |

### 方式 2：OpenAI Embedding（廣泛相容）

```python
from openai import OpenAI

openai_client = OpenAI(api_key="your-openai-key")

response = openai_client.embeddings.create(
    input="Spring Boot 的啟動流程",
    model="text-embedding-3-small"   # 1536 維，便宜
    # model="text-embedding-3-large"  # 3072 維，更準
)
vector = response.data[0].embedding
```

---

## 二、相似度計算

兩個向量的語意相似度，用**餘弦相似度（Cosine Similarity）**計算：

```python
import numpy as np

def cosine_similarity(v1: list[float], v2: list[float]) -> float:
    """計算兩個向量的相似度（-1 到 1，越高越相似）"""
    a = np.array(v1)
    b = np.array(v2)
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))

# 範例
v_react = get_embedding("React 的 useEffect hook")
v_hook = get_embedding("React Hook 的副作用處理")
v_java = get_embedding("Java Spring Boot Controller")

print(cosine_similarity(v_react, v_hook))   # ~0.92（很相似）
print(cosine_similarity(v_react, v_java))   # ~0.45（不太相關）
```

---

## 三、簡單的語意搜尋（不需要 Vector DB）

小規模（< 1 萬筆）可以直接用 numpy 暴力搜尋：

```python
# -*- coding: utf-8 -*-
import numpy as np
import json
from pathlib import Path

class SimpleVectorStore:
    """輕量的本地向量儲存（適合小規模）"""

    def __init__(self, path: str = "vectors.json"):
        self.path = Path(path)
        self.data = []  # [{text, vector, metadata}]
        if self.path.exists():
            self.data = json.loads(self.path.read_text(encoding="utf-8"))

    def add(self, text: str, vector: list[float], metadata: dict = None):
        self.data.append({"text": text, "vector": vector, "metadata": metadata or {}})
        self.path.write_text(json.dumps(self.data, ensure_ascii=False), encoding="utf-8")

    def search(self, query_vector: list[float], top_k: int = 5) -> list[dict]:
        """找出最相似的 top_k 筆"""
        if not self.data:
            return []

        q = np.array(query_vector)
        scores = []
        for item in self.data:
            v = np.array(item["vector"])
            score = float(np.dot(q, v) / (np.linalg.norm(q) * np.linalg.norm(v)))
            scores.append((score, item))

        scores.sort(key=lambda x: x[0], reverse=True)
        return [{"score": s, **item} for s, item in scores[:top_k]]
```

---

## 四、實際應用：程式碼語意搜尋

找出功能相似的函數（不管命名不同）：

```python
import anthropic
import voyageai

client = anthropic.Anthropic()
vo = voyageai.Client()
store = SimpleVectorStore("code_index.json")

def index_code_file(file_path: str):
    """把 Python 檔案的每個函數建立索引"""
    import ast
    source = Path(file_path).read_text(encoding="utf-8")
    tree = ast.parse(source)

    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef):
            func_code = ast.get_source_segment(source, node)
            if func_code and len(func_code) > 50:
                vector = vo.embed([func_code], model="voyage-code-3").embeddings[0]
                store.add(
                    text=func_code,
                    vector=vector,
                    metadata={"file": file_path, "function": node.name, "line": node.lineno}
                )
                print(f"  已索引：{node.name}")

def search_code(query: str):
    """用自然語言搜尋程式碼"""
    q_vector = vo.embed([query], model="voyage-code-3").embeddings[0]
    results = store.search(q_vector, top_k=3)

    for r in results:
        meta = r["metadata"]
        print(f"\n[相似度 {r['score']:.3f}] {meta['file']}:{meta['line']} {meta['function']}()")
        print(r["text"][:200] + "...")

# 使用
# index_code_file("02_Jira_MCP/server.py")
# search_code("驗證輸入格式是否正確")
```

---

## 五、Embedding 的重要限制

| 限制 | 說明 |
|------|------|
| **維度固定** | 不同模型的向量維度不同，不能混用 |
| **最大輸入長度** | 通常 8192 token，超過需要截斷或切段 |
| **語言差異** | 跨語言搜尋效果取決於模型是否支援多語言 |
| **更新成本** | 文件修改後需要重新計算 embedding |

---

## Embedding vs 關鍵字搜尋

> 兩者通常**組合使用**（Hybrid Search），效果最好：
> - 關鍵字搜尋負責精確比對
> - Embedding 負責語意理解
> - 兩個分數加權合併（BM25 + cosine）

---

## 動手練習

1. 對這個專案的所有 `.md` 教學檔案做 embedding
2. 搜尋「怎麼讓 AI 不要亂說話」，看看能不能找到資安相關文件
3. 比較同一個問題用關鍵字搜尋 vs 語意搜尋的結果差異
