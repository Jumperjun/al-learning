# 從零學會寫 Claude Code Skill

Skill 就是你替 Claude Code 自訂的 `/指令`。
輸入 `/my-skill 參數` 時，Claude 會載入你寫的 SKILL.md，按照你的指示工作。

---

## 第一步：選擇格式

### 舊格式（`.claude/commands/`）
```
.claude/
└── commands/
    └── my-skill.md     ← 直接放 .md 檔，檔名就是指令名
```

**優點**：簡單，一個檔案搞定。  
**缺點**：frontmatter 只有 `description` 一個欄位，功能有限。

### 新格式（`.claude/skills/`）—— 建議用這個
```
.claude/
└── skills/
    └── my-skill/
        ├── SKILL.md        ← 主檔案（名稱固定是 SKILL.md）
        ├── helper.sh       ← 可選：輔助腳本
        └── template.txt    ← 可選：任何支援檔案
```

**優點**：支援完整 frontmatter，可限制工具、設定子代理人、動態注入 context。

> 本教學主要使用新格式。兩者在觸發方式上完全一樣：`/my-skill`。

---

## 第二步：最小可用 Skill

建立 `.claude/skills/greet/SKILL.md`：

```markdown
---
description: 用指定語言問候某人
---

請用 $ARGUMENTS 問候我。
```

觸發：`/greet 日文`

Claude 看到的 prompt：「請用 日文 問候我。」

**就這樣。** `description` 強烈建議填（沒填就不會出現在 `/help` 清單），其餘全選填。

---

## 第三步：Frontmatter 欄位完整說明

```yaml
---
# ── 識別 ─────────────────────────────────────────────────
name: my-skill                              # 指令名稱（不填則用資料夾名）
description: 一句話說明這個 skill 做什麼    # 強烈建議填，/help 時顯示
when_to_use: 當使用者說「...」時            # 給 Claude 看的觸發時機說明

# ── 使用者輸入 ────────────────────────────────────────────
argument-hint: <檔案路徑>                   # 提示使用者輸入什麼
arguments:                                  # 具名參數定義（選填）
  - name: file_path
    description: 要分析的檔案路徑

# ── 執行控制 ──────────────────────────────────────────────
disable-model-invocation: false             # true = 不叫 Claude，純 shell
user-invocable: true                        # false = 只有 Claude 能觸發

# ── 工具與模型 ────────────────────────────────────────────
allowed-tools:                              # 限制可用工具
  - Read
  - Bash
  - Edit
model: claude-haiku-4-5-20251001            # 覆蓋這個 skill 的模型
effort: low                                 # low / medium / high

# ── 路徑限制（選填）──────────────────────────────────────
paths:                                      # 只有這些路徑的檔案開啟時才出現
  - "src/**/*.ts"
  - "src/**/*.tsx"

# ── 子代理人（進階）────────────────────────────────────────
context: fork                               # fork = 在新對話裡執行
agent: react-reviewer                       # 使用指定 subagent 執行

# ── 其他 ──────────────────────────────────────────────────
shell: powershell                           # bash（預設）或 powershell
---
```

---

## 第四步：三種輸入方式

### 方式 1：`$ARGUMENTS`（最常用）

把使用者輸入的所有文字塞進來：

```markdown
---
description: 解釋這段程式碼
---

請解釋以下程式碼，假設讀者是初學者：

$ARGUMENTS
```

`/explain def foo(): return 42` → `$ARGUMENTS` = `def foo(): return 42`

---

### 方式 2：`$0`, `$1`, `$2`（位置參數，**0-based**）

```markdown
---
description: 把檔案從某語言轉成另一語言
---

把 $0 這個檔案從 $1 翻譯成 Python。
```

`/translate app.js JavaScript` → `$0` = `app.js`，`$1` = `JavaScript`

> ⚠️ **注意**：Claude Code Skill 的位置參數是 **0-based**（從 `$0` 開始），
> 跟 Bash 的 `$1` 慣例不同，這是容易踩到的地雷。

---

### 方式 3：`` !`command` ``（動態注入，超重要）

Skill 載入時，自動執行 shell 指令並把**輸出**插入：

```markdown
---
description: 根據目前改動寫 commit message
---

以下是目前的 git diff：

!`git diff --cached`

請幫我寫一個 commit message（中文，50 字以內）。
```

Claude 看到的是 git diff 的**實際內容**，不是指令本身。

**更多例子：**
```
!`git branch --show-current`    ← 目前分支名稱
!`cat package.json`             ← 讀取設定檔
!`python --version`             ← 環境資訊
!`date /t`                      ← 今天日期（Windows）
!`ls src/`                      ← 列出目錄
```

---

### 內建變數

| 變數 | 內容 |
|------|------|
| `${CLAUDE_SESSION_ID}` | 目前對話 ID |
| `${CLAUDE_EFFORT}` | 目前 effort 等級 |
| `${CLAUDE_SKILL_DIR}` | 這個 Skill 的資料夾絕對路徑 |

---

## 第五步：四種 Skill 類型

### 類型 A：基礎型（最常用）

接收輸入，Claude 按照你的規格處理。

```markdown
---
description: 摘要任意檔案
argument-hint: <檔案路徑>
allowed-tools:
  - Read
---

請讀取 $ARGUMENTS，然後：
1. 用 3 句話說明這個檔案做什麼
2. 列出最重要的 3 個函數或區塊
3. 指出任何潛在問題
```

---

### 類型 B：動態 Context 型

自動帶入環境資訊，不需要使用者輸入。

```markdown
---
description: 對目前 git 改動做 code review
allowed-tools:
  - Read
  - Bash
---

## 待審查的改動

!`git diff HEAD`

## 近期 commit

!`git log --oneline -5`

請做 code review，檢查：bug 風險、安全性、效能、可讀性。
```

---

### 類型 C：純 Shell 型

完全不叫 Claude，直接執行 shell 指令（速度最快）。

```markdown
---
description: 執行 pytest
disable-model-invocation: true
---

python -m pytest --tb=short -q
```

`/run-tests` → 直接在終端跑 pytest，不消耗任何 API token。

也可以執行多個指令：
```markdown
---
description: 格式化並執行 lint
disable-model-invocation: true
---

black . && flake8 .
```

---

### 類型 D：子代理人型（最進階）

在**獨立的新對話**裡執行，不影響主對話歷史。
適合：大量讀檔、長輸出、你不想污染主線的任務。

```markdown
---
description: 完整安全掃描整個專案
context: fork
effort: high
allowed-tools:
  - Read
  - Bash
  - Glob
  - Grep
---

你是資安專家，請對這個專案做完整安全審查。

## 專案結構

!`find . -name "*.py" | head -50`

## 檢查項目

1. 找出所有 eval() / exec() 的使用
2. 找出硬編碼的 API key 或密碼
3. 找出缺少輸入驗證的地方
4. 找出 SQL injection 風險

為每個問題提供：檔案 + 行號 + 修復建議。
```

---

## 第六步：Skill 的 Hooks（進階）

可以在 skill 的 frontmatter 加 hooks，只在這個 skill 執行期間生效：

```yaml
---
description: 執行危險操作前先確認
hooks:
  PreToolUse:
    - matcher: "Bash"
      hooks:
        - type: command
          command: "python .claude/hooks/guard.py"
          once: true    # 每個 session 只跑一次
---
```

---

## 完整學習路徑

1. 看 `範例/01_基礎型.md` → 自己建一個能用的 Skill
2. 看 `範例/02_動態注入.md` → 學會 `` !`command` `` 語法
3. 看 `範例/03_純Shell執行.md` → 把重複的終端指令包成 Skill
4. 看 `範例/04_子代理人.md` → 學會 `context: fork`
5. 完成 `練習題目.md` 的 3 個練習
