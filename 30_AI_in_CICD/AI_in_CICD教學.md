# AI in CI/CD 完整教學

把 AI 接進 GitHub Actions，讓每次 PR 自動有 code review、測試生成、安全掃描。
不需要人工觸發，push code 就自動跑。

---

## 可以自動化的事

| 任務 | 觸發時機 | 效益 |
|------|---------|------|
| Code Review | PR 開啟時 | 基本問題在人工 review 前就找到 |
| 自動生成測試 | 新增程式碼時 | 確保每段新程式碼都有測試 |
| 安全掃描 | 每次 push | 第一時間發現安全問題 |
| Commit message 品質 | push 時 | 保持 commit 訊息規範 |
| PR 摘要生成 | PR 開啟時 | reviewer 快速了解改動 |

---

## 一、環境設定

在 GitHub repo 設定 Secret：
```
Settings → Secrets and variables → Actions → New repository secret
ANTHROPIC_API_KEY = sk-ant-xxx
```

---

## 二、自動 PR Review（最常用）

`.github/workflows/ai-review.yml`：

```yaml
name: AI Code Review

on:
  pull_request:
    types: [opened, synchronize]
    paths:
      - "src/**/*.java"
      - "src/**/*.tsx"
      - "src/**/*.ts"

jobs:
  ai-review:
    runs-on: ubuntu-latest
    permissions:
      pull-requests: write   # 允許寫入 PR 評論

    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0    # 拿完整 git 歷史

      - name: Get PR diff
        id: diff
        run: |
          git diff origin/${{ github.base_ref }}...HEAD > pr_diff.txt
          echo "diff_size=$(wc -l < pr_diff.txt)" >> $GITHUB_OUTPUT

      - name: AI Review
        if: steps.diff.outputs.diff_size > 0
        env:
          ANTHROPIC_API_KEY: ${{ secrets.ANTHROPIC_API_KEY }}
        run: |
          python .github/scripts/ai_review.py pr_diff.txt > review.md

      - name: Post Review Comment
        uses: actions/github-script@v7
        with:
          script: |
            const fs = require('fs');
            const review = fs.readFileSync('review.md', 'utf8');

            github.rest.issues.createComment({
              issue_number: context.issue.number,
              owner: context.repo.owner,
              repo: context.repo.repo,
              body: `## 🤖 AI Code Review\n\n${review}`
            });
```

`.github/scripts/ai_review.py`：

```python
# -*- coding: utf-8 -*-
import anthropic
import sys
from pathlib import Path

def review_pr(diff_file: str) -> str:
    diff = Path(diff_file).read_text(encoding="utf-8")

    # 如果 diff 太長，截斷（GitHub Actions 有時間限制）
    if len(diff) > 30000:
        diff = diff[:30000] + "\n\n[... diff 過長，已截斷 ...]"

    client = anthropic.Anthropic()

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=2000,
        system="""你是資深後端工程師，專門做 Java Spring Boot 和 React 的 code review。

Review 重點（依優先級）：
1. 🔴 安全問題：SQL injection、XSS、未驗證輸入、硬編碼密鑰
2. 🟡 Bug 風險：null pointer、錯誤的判斷條件、邊界條件
3. 🟠 效能問題：N+1 查詢、不必要的計算
4. 🟢 程式碼品質：可讀性、命名、重複程式碼

格式要求：
- 用 Markdown 表格列出所有問題
- 每個問題標明嚴重度 emoji（🔴🟡🟠🟢）
- 說明問題所在（指向 diff 的 +/- 行）
- 給出具體修改建議
- 最後一段：總體評價（3 句話）
- 用繁體中文

如果沒有明顯問題，說「這個 PR 品質良好，沒有發現明顯問題。」""",
        messages=[{
            "role": "user",
            "content": f"請 review 以下 PR diff：\n\n```diff\n{diff}\n```"
        }]
    )

    return response.content[0].text

if __name__ == "__main__":
    result = review_pr(sys.argv[1])
    print(result)
```

---

## 三、自動生成測試

```yaml
# .github/workflows/generate-tests.yml
name: Generate Missing Tests

on:
  pull_request:
    paths: ["src/main/**/*.java"]

jobs:
  generate-tests:
    runs-on: ubuntu-latest
    permissions:
      pull-requests: write
      contents: write

    steps:
      - uses: actions/checkout@v4
      - name: Find files without tests
        run: |
          python .github/scripts/find_untested.py > untested_files.txt

      - name: Generate tests
        env:
          ANTHROPIC_API_KEY: ${{ secrets.ANTHROPIC_API_KEY }}
        run: |
          python .github/scripts/generate_tests.py untested_files.txt
```

```python
# .github/scripts/generate_tests.py
# -*- coding: utf-8 -*-
import anthropic
import sys
from pathlib import Path

client = anthropic.Anthropic()

def generate_junit_test(java_file: Path) -> str:
    source_code = java_file.read_text(encoding="utf-8")

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=3000,
        messages=[{
            "role": "user",
            "content": f"""為以下 Java 類別生成完整的 JUnit 5 測試：

```java
{source_code}
```

要求：
- 使用 JUnit 5 + Mockito
- 涵蓋正常情況、邊界條件、例外情況
- 測試方法命名：methodName_scenario_expectedResult
- 使用 @DisplayName 加中文說明
- 只輸出 Java 程式碼，不要其他說明"""
        }]
    )
    return response.content[0].text

for file_path in Path("untested_files.txt").read_text().splitlines():
    java_file = Path(file_path)
    if java_file.exists():
        test_code = generate_junit_test(java_file)
        test_file = Path(f"src/test/java/{java_file.stem}Test.java")
        test_file.write_text(test_code, encoding="utf-8")
        print(f"生成測試：{test_file}")
```

---

## 四、Commit Message 品質檢查

```yaml
# .github/workflows/commit-check.yml
name: Check Commit Messages

on: [push]

jobs:
  check-commits:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 10

      - name: Check recent commits
        env:
          ANTHROPIC_API_KEY: ${{ secrets.ANTHROPIC_API_KEY }}
        run: |
          git log --oneline -5 > recent_commits.txt
          python .github/scripts/check_commits.py recent_commits.txt
```

```python
# check_commits.py
import anthropic, sys
from pathlib import Path

commits = Path(sys.argv[1]).read_text()
client = anthropic.Anthropic()

response = client.messages.create(
    model="claude-haiku-4-5-20251001",
    max_tokens=500,
    messages=[{"role": "user", "content": f"""評估這些 commit message 的品質：

{commits}

標準：
- 動詞開頭（Add/Fix/Update/Remove）
- 說明「做了什麼」而不只是「改了檔案」
- 50 字以內

只回答 JSON：{{"all_good": true/false, "bad_commits": ["有問題的 commit 和原因"]}}"""}]
)

import json
result = json.loads(response.content[0].text)
if not result["all_good"]:
    print("❌ Commit message 品質問題：")
    for issue in result["bad_commits"]:
        print(f"  - {issue}")
    sys.exit(1)
else:
    print("✅ Commit messages 品質良好")
```

---

## 五、費用控制

CI/CD 每次都跑 AI 可能費用很快累積：

```yaml
# 只在 label 為 "needs-review" 時才跑 AI review
on:
  pull_request:
    types: [labeled]

jobs:
  ai-review:
    if: github.event.label.name == 'needs-review'
```

```python
# 或在腳本裡限制 diff 大小
if len(diff) > 50000:
    print("⚠️ Diff 過大（> 50K chars），跳過 AI Review")
    sys.exit(0)
```

---

## 動手練習

1. 在你的 repo 建立 `ai-review.yml`，測試 PR 自動 review
2. 調整 review prompt，讓它更符合你團隊的 coding standard
3. 加入費用控制：只有改動超過 10 行才觸發 AI review
