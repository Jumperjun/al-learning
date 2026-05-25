# Subagents 完整教學

Subagent 是有獨立 context 的專門 AI 助手。
Claude 把「會污染主對話的任務」委派出去，只拿回結果摘要。

---

## 一、為什麼要用 Subagent？

| 情境 | 不用 Subagent | 用 Subagent |
|------|--------------|-------------|
| 搜尋 100 個檔案 | 全部塞進主 context | Explore agent 搜完只回傳摘要 |
| 做大型 code review | 讀完所有改動佔滿 context | 專門 reviewer 處理後回傳清單 |
| 規劃複雜任務 | 研究 + 規劃全在主對話 | Plan agent 研究後只回傳計畫 |
| 跑測試 | 輸出全塞進對話 | 背景跑，只報告結果 |

**核心價值：主對話的 context 保持乾淨，品質不下降。**

---

## 二、內建 Subagents（不需設定，Claude 自動使用）

### Explore
```
Model:  Haiku（速度快、費用低）
工具:   只有唯讀工具（Read、Grep、Glob）
用途:   搜尋和分析 codebase，不做任何修改
特點:   不載入你的 CLAUDE.md，只看 code
```

你說：「找出所有跟 UserService 相關的檔案」
→ Claude 自動派 Explore 去搜尋，不污染主對話

### Plan
```
Model:  繼承主對話
工具:   只有唯讀工具
用途:   進入 plan mode 時，先研究再提計畫
特點:   不載入你的 CLAUDE.md
```

按下 Plan Mode → Claude 派 Plan agent 研究 → 回傳給主對話做計畫

### General-purpose
```
Model:  繼承主對話
工具:   所有工具
用途:   複雜的多步驟任務
特點:   有讀寫權限，可以修改檔案
```

---

## 三、建立自己的 Subagent

### 方法 1：用指令建立（建議）

```
在 Claude Code 裡輸入：
/agents
```

選擇 Library → Create new agent → 填入描述 → Claude 自動生成

### 方法 2：手動建立檔案

**存放位置：**

| 位置 | 路徑 | 適用範圍 |
|------|------|---------|
| 專案（提交 git） | `.claude/agents/<名稱>.md` | 這個專案 |
| 個人（所有專案） | `~/.claude/agents/<名稱>.md` | 你所有專案 |

**基本格式：**

```markdown
---
name: code-reviewer
description: 對 code 做詳細 review，找出 bug、安全問題、效能問題。當使用者完成功能或要提交 PR 時使用。
tools: Read, Grep, Glob
model: sonnet
---

你是一個資深 code reviewer，有 10 年 React 和 Java Spring Boot 經驗。

當被委派任務時：
1. 閱讀相關的程式碼
2. 找出 bug 風險、安全漏洞、效能問題
3. 提供具體的修改建議（說明行號）
4. 用繁體中文回覆
```

---

## 四、完整 Frontmatter 欄位

```yaml
---
# 必填
name: my-agent                    # 唯一識別名稱，小寫+連字號
description: 當...時使用這個 agent  # Claude 用這個決定何時委派

# 工具控制
tools: Read, Grep, Glob, Bash     # 允許的工具（不填 = 繼承全部）
disallowedTools: Write, Edit      # 明確禁止的工具

# 模型選擇
model: haiku                      # sonnet / opus / haiku / inherit
                                  # haiku = 省錢省時間

# 行為控制
maxTurns: 10                      # 最多執行幾輪，防止無限迴圈
effort: low                       # low / medium / high / xhigh / max
background: false                 # true = 背景執行，不等它完成

# 進階
permissionMode: default           # default / acceptEdits / auto / plan
isolation: worktree               # worktree = 在獨立 git 分支執行
memory: project                   # user/project/local = 跨 session 記憶

# 外觀
color: blue                       # red/blue/green/yellow/purple/orange/pink/cyan
---

這裡是系統 prompt（告訴這個 subagent 它是誰、要做什麼）
```

---

## 五、實際場景範例

### 範例 1：React Code Reviewer（省錢版）

```markdown
---
name: react-reviewer
description: 專門 review React/TypeScript 的 code，找出 re-render 問題、hook 誤用、型別問題。
tools: Read, Grep, Glob
model: haiku
---

你是 React 專家，review 時重點關注：
1. 不必要的 re-render（缺少 useMemo、useCallback）
2. useEffect dependency array 不完整
3. TypeScript 型別安全問題
4. 元件過大（超過 150 行考慮拆分）

每個問題說明：檔案路徑 + 行號 + 問題說明 + 修改建議。
```

### 範例 2：Java API Reviewer

```markdown
---
name: java-api-reviewer
description: review Java Spring Boot 的 API 程式碼，找出安全漏洞、缺少 validation、事務問題。
tools: Read, Grep, Glob
model: sonnet
---

你是 Java Spring Boot 資深工程師，review 時關注：
1. Controller 有沒有做 @Valid 參數驗證
2. Service 層有沒有正確的 @Transactional
3. 有沒有 SQL injection 風險（原生 SQL 查詢）
4. 敏感資訊有沒有記錄在 log 裡
5. Exception 處理是否完整

用繁體中文，每個問題標明檔案和行號。
```

### 範例 3：TODO 追蹤器（背景執行）

```markdown
---
name: todo-tracker
description: 找出專案裡所有的 TODO、FIXME、HACK 註解，整理成清單。
tools: Grep, Glob
model: haiku
background: true
---

搜尋專案中所有的技術債標記，包括：
- TODO：未完成的功能
- FIXME：已知的 bug
- HACK：暫時性的解法
- NOTE：重要備忘

整理成表格：檔案 | 行號 | 類型 | 內容
```

### 範例 4：測試覆蓋率分析（帶持久記憶）

```markdown
---
name: test-analyst
description: 分析哪些程式碼缺少測試，追蹤測試覆蓋率改善情況。
tools: Read, Grep, Glob, Bash
model: sonnet
memory: project
---

你是測試品質專家，每次被呼叫時：
1. 找出最近修改但沒有對應測試的檔案
2. 比對上次記憶，追蹤覆蓋率變化
3. 優先建議高風險、無測試的區域

把分析結果記進你的 memory，方便下次比較進展。
```

---

## 六、費用控制策略

```
任務類型          建議 model    理由
────────────────────────────────────────
搜尋、grep        haiku         只需要讀懂 code，不需要深度推理
初步 code review  haiku         快速掃描問題
深度架構分析      sonnet        需要理解複雜關係
安全審查          opus          需要最高精確度
寫程式碼          sonnet/opus   品質直接影響產出
```

---

## 七、Skill 的 context: fork vs Subagent

**容易搞混！這兩個都會開新 context：**

| | Skill（context: fork） | Subagent |
|--|----------------------|---------|
| 定義位置 | `.claude/skills/` | `.claude/agents/` |
| 觸發方式 | `/skill-name` | Claude 自動判斷或你說「用 xxx agent」 |
| context 內容 | SKILL.md 的指示 | 你寫的系統 prompt |
| 適合 | 固定流程的任務 | 持續可用的專家角色 |
| 範例 | `/security-audit`（固定步驟的掃描） | `code-reviewer`（隨時可用的 reviewer） |

---

## 八、常見問題

### Subagent 什麼時候會被呼叫？

Claude 根據 `description` 判斷。
description 寫得越清楚，觸發越準確。

```markdown
# ❌ 太模糊
description: 幫忙做事情

# ✅ 明確的觸發條件
description: 專門 review TypeScript 程式碼的品質和安全性。
當使用者說「review 這個」、「幫我看看這段 code」或要準備 PR 時使用。
```

### 如何明確指定用哪個 agent？

```
「用 react-reviewer 幫我看 src/components/UserForm.tsx」
「請 java-api-reviewer 檢查剛才寫的 Controller」
```

### Subagent 可以呼叫其他 Subagent 嗎？

**不行。** Subagent 不能再委派給其他 subagent（防止無限遞迴）。

---

## 動手練習

1. 用 `/agents` 指令建立一個 `code-reviewer` subagent，model 選 haiku
2. 說「幫我找出這個專案所有的 TODO 註解」，觀察 Claude 是否自動用 Explore agent
3. 手動建立 `.claude/agents/java-reviewer.md`，設定只能用唯讀工具
4. 測試：「用 java-reviewer 幫我看這個 Service」
