# Fine-tuning 完整教學

Fine-tuning 是用你自己的資料微調模型，讓它更符合你的特定需求。
但 fine-tuning 通常是「最後手段」，先把其他方法用完再考慮。

---

## 什麼時候需要 Fine-tuning？

```
先問自己：
1. Prompt Engineering 試過了嗎？（Few-shot、CoT 等）
2. RAG 試過了嗎？（補充領域知識）
3. 上面都試過，效果還是不夠好？→ 考慮 Fine-tuning
```

### Fine-tuning 真正有效的場景

| 場景 | 說明 |
|------|------|
| **固定輸出格式** | 你的公司有特殊的 JSON 格式，prompt 很難穩定輸出 |
| **特定語氣/風格** | 要求用公司特有的說話方式回答 |
| **領域術語** | 大量行業特有縮寫（金融、醫療、法律）|
| **大量重複任務** | 每次都需要很長的 system prompt，fine-tuning 後可以省 token |
| **隱私需求** | 不想把敏感資料放進 prompt |

### Fine-tuning **沒有用**的場景

| 錯誤期望 | 現實 |
|---------|------|
| 「讓模型學到最新知識」| 用 RAG，不是 fine-tuning |
| 「讓模型完全不出錯」| 不可能，fine-tuning 無法消除幻覺 |
| 「提升推理能力」| 推理能力取決於基礎模型，fine-tuning 影響有限 |

---

## 一、準備訓練資料

Fine-tuning 需要「輸入 → 輸出」的配對範例。**品質比數量重要。**

### 格式（JSONL）

```jsonl
{"messages": [{"role": "user", "content": "分析這個 bug：NullPointerException in UserService.java:42"}, {"role": "assistant", "content": "**根本原因**：userRepository.findById() 可能回傳 null，未做 null check。\n\n**修復方式**：\n```java\nOptional<User> user = userRepository.findById(id);\nif (user.isEmpty()) {\n    throw new UserNotFoundException(id);\n}\n```\n\n**預防措施**：啟用 @NonNull 注解，加入 Optional 返回值慣例。"}]}
{"messages": [{"role": "user", "content": "估算這個 feature 的工時：新增 OAuth2 登入"}, {"role": "assistant", "content": "**工時估算：8-12 小時**\n\n分項：\n- 後端 Spring Security OAuth2 設定：3h\n- 資料庫 schema 調整：1h\n- 前端 OAuth 流程：2h\n- 測試（unit + integration）：2h\n- Buffer（不可預期問題）：2h\n\n**風險**：如果是第一次整合 OAuth，可能需要額外 4h 學習時間。"}]}
```

### 生成訓練資料的技巧

```python
# 用 Claude 幫你生成訓練資料（Bootstrap）
def generate_training_examples(scenario_type: str, n: int = 50) -> list[dict]:
    """讓 Claude 生成訓練資料"""
    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=4096,
        messages=[{"role": "user", "content": f"""生成 {n} 個 {scenario_type} 的訓練資料。
每個範例包含：使用者輸入 + 理想的 AI 回應。
輸出 JSON array。

範例情境：{scenario_type}
風格要求：
- 使用繁體中文
- 技術詞彙準確
- 回應結構一致（先結論，再說明）"""}]
    )
    return json.loads(response.content[0].text)

# ⚠️ 重要：AI 生成的資料要人工審查，才能保證品質
```

### 資料品質檢查清單

```
□ 至少 50-100 個範例（越多越好）
□ 涵蓋所有你想要的情境
□ 輸出格式完全一致
□ 沒有矛盾的範例（同樣的輸入有不同的期望輸出）
□ 人工審查過，確認答案是正確的
□ train / validation = 9:1 分割
```

---

## 二、Anthropic Fine-tuning（目前為付費功能）

```python
# 目前 Anthropic fine-tuning 需要聯繫業務，或透過 AWS Bedrock
# 以下是 API 概念示意（實際 API 細節請查官方文件）

import anthropic

client = anthropic.Anthropic()

# 1. 上傳訓練資料
with open("train.jsonl", "rb") as f:
    file = client.beta.files.upload(
        file=("train.jsonl", f, "application/jsonl")
    )

# 2. 建立 fine-tuning job
job = client.beta.fine_tuning.jobs.create(
    model="claude-haiku-4-5-20251001",   # 基礎模型
    training_file=file.id,
    hyperparameters={
        "n_epochs": 3,          # 訓練幾輪
        "batch_size": 8,
        "learning_rate_multiplier": 1.0
    }
)

print(f"Job ID: {job.id}, 狀態: {job.status}")

# 3. 等待完成
while job.status != "succeeded":
    import time
    time.sleep(30)
    job = client.beta.fine_tuning.jobs.retrieve(job.id)
    print(f"狀態：{job.status}")

fine_tuned_model = job.fine_tuned_model
print(f"完成！模型：{fine_tuned_model}")
```

---

## 三、AWS Bedrock Fine-tuning（更成熟的替代）

```python
import boto3

bedrock = boto3.client("bedrock", region_name="us-east-1")

# 建立 fine-tuning job
response = bedrock.create_model_customization_job(
    jobName="my-jira-assistant",
    baseModelIdentifier="anthropic.claude-haiku-4-5-20251001-v1:0",
    roleArn="arn:aws:iam::xxx:role/BedrockRole",
    trainingDataConfig={"s3Uri": "s3://my-bucket/training.jsonl"},
    validationDataConfig={"validators": [{"s3Uri": "s3://my-bucket/validation.jsonl"}]},
    outputDataConfig={"s3Uri": "s3://my-bucket/output/"},
    hyperParameters={
        "epochCount": "3",
        "batchSize": "8",
        "learningRateMultiplier": "1"
    }
)
```

---

## 四、Fine-tuning vs RAG 決策樹

```
你的問題是？
│
├── 模型不知道你公司的資料 → RAG（不需要 fine-tuning）
│
├── 模型輸出格式不穩定 → 先試 Structured Output
│   │
│   └── 還是不夠穩定 → Fine-tuning
│
├── 模型語氣不符合品牌 → Fine-tuning（少量範例即可）
│
├── 模型對領域術語理解不對 → Fine-tuning + RAG
│
└── 每次 prompt 太長，費用太高 → Fine-tuning（可以省 token）
```

---

## 五、成本考量

| 項目 | 費用 |
|------|------|
| 資料準備 | 人力（最貴）|
| Fine-tuning 計算費用 | 以 token 計算，通常 $10-$100 |
| 微調後模型推論費用 | 比基礎模型貴（約 1.5-2x）|
| 維護（資料更新）| 資料變了要重新訓練 |

> Fine-tuning 後的模型**推論費用更貴**，要確認省下的 prompt token 費用值得這個代價。

---

## 動手練習

1. 收集你工作中 20-30 個典型的 Jira ticket，手動標注理想的分類和估時結果
2. 比較：用 Few-shot prompt vs Fine-tuning（假設有資源），哪個更划算？
3. 用 Claude 自動生成 100 個訓練範例，然後人工篩選出 50 個高品質的
