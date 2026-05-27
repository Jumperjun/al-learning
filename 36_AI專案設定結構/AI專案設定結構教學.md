# AI 專案設定結構完整教學

多個 AI 工具同時使用同一個專案時，每個 AI 都有自己的設定檔。
本章說明如何組織這些檔案，讓 Claude Code、Gemini CLI、GitHub Copilot、Cursor 都能讀到正確的規範。

---

## 一、完整資料夾結構總覽

```
your-project/
│
│  ── 🤝 多 AI 共用層 ──────────────────────────────────────────
├── AGENTS.md                          ← 所有 AI 共同規範（主要內容全寫這裡）
├── GEMINI.md                          ← Gemini CLI（通常只寫一行 @AGENTS.md）
│
│  ── 🟠 Claude Code 專屬 ─────────────────────────────────────
├── CLAUDE.md                          ← @AGENTS.md + Claude 特有設定
├── CLAUDE.local.md                    ← 🔒 gitignore：個人偏好，不 commit
│
├── .claude/                           ← Claude Code 核心（commit 進 git）
│   ├── settings.json                  ← 工具權限 + hooks 設定（commit）
│   ├── settings.local.json            ← 🔒 gitignore：個人本機設定
│   │
│   ├── rules/                         ← 路徑範圍規則（按檔案類型自動載入）
│   │   ├── frontend.md                ← paths: ["**/*.tsx"] → React 規則
│   │   ├── backend.md                 ← paths: ["**/*.java"] → Spring Boot 規則
│   │   ├── testing.md                 ← paths: ["**/*.test.*"] → 測試規則
│   │   └── security.md                ← 無 paths → 每次都載入
│   │
│   ├── skills/                        ← 可重複工作流程（/skill-name 觸發）
│   │   ├── review-pr/
│   │   │   ├── SKILL.md               ← 技能主檔（必要）
│   │   │   ├── checklist.md           ← 輔助：review 檢查清單
│   │   │   └── template.md            ← 輔助：輸出報告模板
│   │   ├── generate-test/
│   │   │   └── SKILL.md
│   │   ├── commit-msg/
│   │   │   └── SKILL.md
│   │   └── api-design/
│   │       ├── SKILL.md
│   │       └── examples.md
│   │
│   ├── agents/                        ← 自訂 Subagent（獨立 context 執行）
│   │   ├── code-reviewer.md           ← 只做 code review，read-only
│   │   ├── test-writer.md             ← 專門生成測試程式碼
│   │   └── doc-writer.md              ← 專門寫技術文件
│   │
│   └── hooks/                         ← 自動執行的 shell 腳本
│       ├── check-forbidden.sh         ← PreToolUse：阻擋危險指令
│       ├── auto-format.sh             ← PostToolUse：寫完自動格式化
│       └── notify-done.sh             ← Stop：Claude 完成時通知
│
│  ── 🔵 GitHub Copilot 專屬 ──────────────────────────────────
├── .github/
│   ├── copilot-instructions.md        ← Copilot 全域規則
│   └── instructions/
│       ├── frontend.instructions.md   ← applyTo: "**/*.tsx"
│       └── backend.instructions.md    ← applyTo: "**/*.java"
│
│  ── 🟣 Cursor 專屬 ─────────────────────────────────────────
├── .cursor/
│   └── rules/
│       ├── global.mdc                 ← 所有檔案都生效
│       ├── react.mdc                  ← globs: "**/*.tsx"
│       └── java.mdc                   ← globs: "**/*.java"
│
│  ── 🟢 Gemini CLI 專屬 ──────────────────────────────────────
└── .gemini/
    └── settings.json                  ← Gemini CLI 行為設定
```

---

## 二、全域設定（~/.claude/，跨所有專案）

```
~/.claude/                             ← 你的電腦，所有專案都生效
├── CLAUDE.md                          ← 個人習慣（所有專案）
├── settings.json                      ← 全域工具權限
│
├── rules/                             ← 個人規則（每個專案都載入）
│   └── preferences.md                 ← 個人程式風格偏好
│
├── skills/                            ← 全域 skills（每個專案都能用）
│   ├── standup/
│   │   └── SKILL.md                   ← /standup → 生成每日站立會議摘要
│   └── explain-error/
│       └── SKILL.md                   ← /explain-error → 解釋錯誤訊息
│
├── agents/                            ← 全域 subagents（每個專案都能用）
│   └── researcher.md                  ← 快速查資料的研究代理人
│
└── projects/
    └── <project-hash>/
        └── memory/                    ← Auto Memory（Claude 自動維護）
            ├── MEMORY.md              ← 記憶索引（啟動時載入前 200 行）
            ├── debugging.md           ← Claude 記錄的除錯模式
            ├── conventions.md         ← Claude 觀察到的程式慣例
            └── commands.md            ← 常用指令（Claude 自動記錄）
```

---

## 三、各元件詳細說明

### AGENTS.md（共用規範主檔）

所有 AI 的**單一真相來源**，主要規範全寫這裡：

```markdown
# 專案通用規範

## 技術棧
- 前端：React 18 + TypeScript 5 + Vite
- 後端：Java 17 + Spring Boot 3.x + Maven
- 資料庫：PostgreSQL 15 + JPA/Hibernate
- 快取：Redis
- 部署：Docker + AWS ECS

## 常用指令
- 前端啟動：npm run dev（port 5173）
- 後端啟動：mvn spring-boot:run（port 8080）
- 全部測試：mvn test / npm test
- 前端建置：npm run build
- 後端建置：mvn package -DskipTests

## 架構規範
- 後端：Controller → Service → Repository 三層，絕不跨層呼叫
- 後端：所有 API 回傳統一用 ApiResponse<T> 包裝
- 後端：例外統一在 GlobalExceptionHandler 處理
- 前端：頁面元件放 pages/，共用元件放 components/
- 前端：API 呼叫統一放 hooks/use*.ts，用 React Query

## 程式碼規範
- Java 方法：超過 20 行考慮拆分
- TypeScript：明確定義型別，禁止 any
- React：函數元件 + Hooks，禁止 class component
- 樣式：Tailwind CSS，禁止 inline style
- 命名：英文，Java 駝峰，檔案 PascalCase（元件）/ camelCase（工具）

## 禁止事項
- 禁止直接 commit 到 main branch（必須 PR）
- 禁止在 Service 層直接寫 SQL
- 禁止 console.log / System.out.println 留在 PR 裡
- 禁止 git push --force
- 禁止 hardcode 密碼或 API key
```

---

### CLAUDE.md（Claude Code 引用主檔）

只放 Claude 特有的東西，共用內容用 `@` 引用：

```markdown
@AGENTS.md

## Claude Code 專屬設定
- 使用繁體中文回答
- 修改 src/payment/ 目錄前先進 Plan Mode 確認
- 程式碼審查優先順序：安全漏洞 → 效能問題 → 邏輯錯誤 → 風格
- 生成程式碼時自動加上繁體中文註解
- 看到 TODO 要主動詢問是否要處理
```

> **引用其他設定檔的方式：**
> ```markdown
> @AGENTS.md                           ← 引用整份檔案
> @docs/api-design-guide.md            ← 引用 API 設計文件
> @package.json                        ← 引用 package.json（讓 Claude 知道指令）
> ```

---

### .claude/rules/（路徑範圍規則）

按檔案類型**只在需要時**才載入，節省 context token：

```markdown
<!-- .claude/rules/frontend.md -->
---
paths:
  - "src/**/*.tsx"
  - "src/**/*.ts"
  - "src/**/*.css"
---

# React / TypeScript 規則

## 元件規範
- 用 React Query（@tanstack/react-query）做資料請求
- 元件 Props 必須定義 interface，命名為 XxxProps
- 狀態管理用 Zustand，複雜 form 用 React Hook Form
- 避免 useEffect 做資料請求（改用 React Query）

## 測試
- 用 Vitest + React Testing Library
- 每個元件至少一個 smoke test
- Mock API 用 msw（Mock Service Worker）
```

```markdown
<!-- .claude/rules/backend.md -->
---
paths:
  - "src/main/java/**/*.java"
  - "src/test/java/**/*.java"
---

# Java Spring Boot 規則

## 層級責任
- Controller：只驗參數 + 呼叫 Service + 回傳 ResponseEntity
- Service：業務邏輯，加 @Transactional（有 DB 操作）
- Repository：繼承 JpaRepository，複雜查詢用 @Query

## API 設計
- GET /resources（列表）、GET /resources/{id}（單筆）
- POST /resources（新增）、PUT /resources/{id}（更新）
- DELETE /resources/{id}（刪除）
- 新增 API 必須同步更新 Swagger（@Operation 注解）

## 例外處理
- 業務例外繼承 BusinessException
- 統一在 GlobalExceptionHandler 轉成 ApiResponse
- 禁止直接 throw RuntimeException
```

```markdown
<!-- .claude/rules/security.md -->
（無 paths → 每次都載入）

# 安全規則（永遠生效）

- SQL：用 JPA / @Query 的 named parameters，禁止 string concatenation
- XSS：前端輸出用 React JSX（自動 escape），禁止 dangerouslySetInnerHTML
- 密碼：用 BCryptPasswordEncoder，禁止 MD5/SHA1
- Token：JWT 放 HttpOnly Cookie，禁止放 localStorage
- 敏感資料：禁止 log 密碼、token、信用卡號
```

---

### .claude/skills/（工作流程技能）

**SKILL.md 完整 frontmatter 欄位：**

```yaml
---
name: review-pr               # 顯示名稱（不影響指令名，指令名 = 資料夾名）
description: >                # Claude 判斷「何時自動使用」的描述（強烈建議填）
  審查目前 git diff 的程式碼品質，輸出結構化報告。
  當使用者說「review」「看程式碼」「PR 準備好了嗎」時使用。
when_to_use: >                # 補充觸發時機（附加到 description 後）
  也適用於 commit 前的自我檢查。
argument-hint: "[branch-name]" # 自動完成時顯示的提示
arguments: [branch]           # 具名參數，對應到 $branch / $0
disable-model-invocation: false  # true = 只能手動 /review-pr，Claude 不自動觸發
user-invocable: true          # false = 只有 Claude 可觸發，不出現在 / 選單
allowed-tools: Bash Read Grep # 此技能執行時不需詢問就能用的工具
model: sonnet                 # 覆蓋此技能使用的模型（sonnet/haiku/opus）
effort: high                  # 思考努力程度（low/medium/high/xhigh/max）
context: fork                 # fork = 在獨立 subagent context 執行（不汙染主對話）
paths:                        # 只在處理這些檔案時自動觸發
  - "src/**/*.java"
  - "src/**/*.tsx"
---

## 當前 git diff

!`git diff main --stat`

!`git diff main`

## Review 指示

按以下順序分析（參考 @checklist.md）：
1. 🔴 安全問題（SQL injection、XSS、敏感資料外洩）
2. 🔴 嚴重 bug（NPE、資料不一致）
3. 🟡 效能問題（N+1 查詢、不必要的 API 呼叫）
4. 🟡 邏輯問題（邊界條件、錯誤處理）
5. 🟢 程式碼風格（命名、結構、可讀性）

輸出格式參考 @template.md，用繁體中文回答。
```

> **動態指令注入（`!`command`` 語法）：**
> 技能載入時 Claude Code 先執行這個指令，把結果嵌入內容裡
> ```
> !`git log --oneline -10`     ← 把最近 10 筆 commit 嵌進來
> !`cat package.json`          ← 把 package.json 內容嵌進來
> !`mvn dependency:tree`       ← 把依賴樹嵌進來
> ```

> **參數替換：**
> ```
> $ARGUMENTS          ← 所有輸入的參數（字串）
> $0 / $1             ← 第 0、1 個位置參數
> $branch             ← 具名參數（需在 frontmatter arguments: [branch] 宣告）
> ${CLAUDE_SESSION_ID} ← 當前 session ID
> ${CLAUDE_SKILL_DIR}  ← 此 SKILL.md 所在的資料夾路徑
> ```

**具名參數範例：**
```yaml
---
description: 建立新的 Spring Boot API endpoint
arguments: [resource, method]  # /new-api user GET
---

幫我在 Spring Boot 專案建立 $method $resource 的 endpoint：
- Controller：UserController
- Service 方法：handle$resource$method()
- 包含 Swagger 文件注解
```

---

### .claude/agents/（自訂 Subagent）

Subagent 在**獨立的 context window** 執行，做完回傳摘要給主對話，
避免大量搜尋結果或日誌汙染主對話。

**Subagent 完整 frontmatter：**

```markdown
---
name: code-reviewer
description: >
  資深 Java/React 程式碼審查員。審查程式碼品質、安全性、效能。
  當需要詳細審查特定檔案或 PR diff 時使用。
tools: Read, Grep, Glob, Bash    # 限制可用工具（read-only 更安全）
disallowedTools: Edit, Write     # 明確禁止的工具
model: sonnet                    # 使用的模型（可用 haiku 節省費用）
permissionMode: plan             # default/plan/acceptEdits/bypassPermissions
maxTurns: 20                     # 最多幾輪對話
effort: high
color: "#4A90D9"                 # 在 UI 的識別顏色
---

你是資深全棧工程師，專門做 Java Spring Boot + React TypeScript 的 code review。

**審查重點：**
1. 安全漏洞（SQL injection、XSS、CSRF、身份驗證缺陷）
2. 效能問題（N+1 查詢、不必要的重新渲染、大型 payload）
3. 業務邏輯錯誤（邊界條件、Null 處理、事務一致性）
4. 程式碼風格（命名、函數長度、單一職責原則）

**輸出格式：**
- 每個問題：[嚴重度] 檔案:行號 - 問題描述 - 修改建議
- 最後給出總分（1-10）和整體評語
- 使用繁體中文
```

```markdown
---
name: test-writer
description: >
  自動生成 JUnit 5 / Vitest 測試程式碼。
  當使用者說「幫我寫測試」「加上 unit test」時使用。
tools: Read, Write, Grep, Glob
model: sonnet
---

你是測試工程師，專門寫 Java JUnit 5 和 React Vitest 測試。

**Java 測試規範：**
- 用 @ExtendWith(MockitoExtension.class)
- Service 測試：mock Repository
- Controller 測試：用 @WebMvcTest + MockMvc
- 測試方法命名：should_行為_when_條件()

**React 測試規範：**
- 用 React Testing Library（不用 Enzyme）
- 測試使用者行為，不測實作細節
- API 請求用 msw mock

收到檔案路徑後，分析程式碼並生成對應的完整測試檔案。
```

---

### .claude/settings.json（工具權限 + Hooks）

```json
{
  "permissions": {
    "allow": [
      "Bash(git log:*)",
      "Bash(git diff:*)",
      "Bash(git status:*)",
      "Bash(git add:*)",
      "Bash(git commit:*)",
      "Bash(npm run:*)",
      "Bash(mvn:*)",
      "Bash(docker ps:*)",
      "Bash(docker logs:*)"
    ],
    "deny": [
      "Bash(rm -rf:*)",
      "Bash(git push --force:*)",
      "Bash(git reset --hard:*)",
      "Bash(DROP TABLE:*)"
    ]
  },
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          {
            "type": "command",
            "command": "bash .claude/hooks/check-forbidden.sh"
          }
        ]
      }
    ],
    "PostToolUse": [
      {
        "matcher": "Write",
        "hooks": [
          {
            "type": "command",
            "command": "bash .claude/hooks/auto-format.sh"
          }
        ]
      }
    ],
    "Stop": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "bash .claude/hooks/notify-done.sh"
          }
        ]
      }
    ]
  }
}
```

---

### .claude/hooks/（Hook 腳本實作）

```bash
# .claude/hooks/check-forbidden.sh
# PreToolUse：阻擋危險指令

#!/bin/bash
# Claude Code 把工具資訊傳進來
INPUT=$(cat)
TOOL=$(echo "$INPUT" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('tool_name',''))" 2>/dev/null)
CMD=$(echo "$INPUT"  | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('tool_input',{}).get('command',''))" 2>/dev/null)

# 阻擋 force push
if echo "$CMD" | grep -q "push --force"; then
  echo '{"decision":"block","reason":"禁止 force push，請改用 --force-with-lease 或建立新 branch"}' 
  exit 0
fi

# 阻擋直接刪除 src 目錄
if echo "$CMD" | grep -qE "rm -rf.*(src|main|webapp)"; then
  echo '{"decision":"block","reason":"不能直接刪除源碼目錄"}'
  exit 0
fi

# 其他：允許
echo '{"decision":"approve"}'
```

```bash
# .claude/hooks/notify-done.sh
# Stop：Claude 完成工作時通知

#!/bin/bash
# Windows 通知（需要 PowerShell）
if command -v powershell.exe &> /dev/null; then
  powershell.exe -Command "
    Add-Type -AssemblyName System.Windows.Forms
    \$notify = New-Object System.Windows.Forms.NotifyIcon
    \$notify.Icon = [System.Drawing.SystemIcons]::Information
    \$notify.Visible = \$true
    \$notify.ShowBalloonTip(3000, 'Claude Code', 'Claude 已完成工作', 'Info')
  " 2>/dev/null
fi

# macOS 通知
if command -v osascript &> /dev/null; then
  osascript -e 'display notification "Claude 已完成工作" with title "Claude Code"'
fi
```

---

### .github/copilot-instructions.md

```markdown
Follow all conventions defined in AGENTS.md.

## Additional Copilot Settings
- When completing Java code, automatically add @param/@return Javadoc
- When completing React components, automatically add TypeScript Props interface
- Prefer suggesting the existing project patterns over introducing new libraries
- For TODO comments, suggest implementation in the same style as nearby code
```

### .github/instructions/frontend.instructions.md

```markdown
---
applyTo: "**/*.tsx,**/*.ts"
---

Use React functional components with TypeScript.
Prefer React Query (@tanstack/react-query) for all API data fetching.
Use Tailwind CSS classes, never inline styles.
Always define component Props as a TypeScript interface named [ComponentName]Props.
```

### .cursor/rules/react.mdc（Cursor 格式）

```
---
description: React TypeScript coding rules
globs: "**/*.tsx,**/*.ts"
alwaysApply: false
---

# React Rules
- Use functional components with TypeScript
- Prefer React Query for data fetching
- Use Tailwind for styling
```

---

## 四、Auto Memory 說明（Claude 自動維護）

不需要你管，Claude 會自動學習並記錄：

```
~/.claude/projects/<hash>/memory/
├── MEMORY.md        ← 索引（每次對話自動載入前 200 行）
│
│   內容範例：
│   # 專案記憶索引
│   - build commands: see commands.md
│   - debug patterns: see debugging.md
│   - 後端 port：8080，前端 port：5173
│   - 測試資料庫：test_db（本機 PostgreSQL）
│
├── commands.md      ← 常用指令（Claude 從對話中自動記錄）
├── debugging.md     ← 你遇到的 bug 和解法
└── conventions.md   ← Claude 觀察到的專案慣例
```

> **管理方式：** 輸入 `/memory` 可以瀏覽和編輯所有記憶檔案

---

## 五、各 AI 讀哪個檔案（速查表）

| AI 工具 | 讀的檔案 | 備註 |
|---------|---------|------|
| **Claude Code** | `CLAUDE.md` + `.claude/rules/`（路徑觸發）| `CLAUDE.md` 裡的 `@AGENTS.md` 自動引用 |
| **Gemini CLI** | `GEMINI.md` | 根目錄或 `.gemini/` |
| **GitHub Copilot** | `.github/copilot-instructions.md` | 支援 glob 分檔 |
| **Cursor** | `.cursor/rules/*.mdc` | 支援 globs frontmatter |
| **Codex CLI** | `AGENTS.md` | 直接讀主規範 |
| **任何 AI** | `AGENTS.md` | 最廣泛支援 |

---

## 六、CLAUDE.md 正確的載入順序

Claude Code 從多個位置載入 CLAUDE.md，**從廣到窄**依序疊加：

```
載入順序（優先級低 → 高）：

1. C:\Program Files\ClaudeCode\CLAUDE.md    ← 公司統一政策（IT 管理）
2. ~/.claude/CLAUDE.md                      ← 你的個人偏好（所有專案）
3. ~/.claude/rules/*.md                     ← 個人規則（所有專案）
4. ./CLAUDE.md  或  ./.claude/CLAUDE.md     ← 專案規範（commit 進 git）
5. ./.claude/rules/*.md                     ← 專案細部規則（路徑觸發）
6. ./CLAUDE.local.md                        ← 個人專案設定（gitignore）
```

---

## 七、決策流程：我需要建哪些？

```
剛開始，只用 Claude Code？
  ✅ CLAUDE.md（根目錄，放技術棧和常用指令）
  ✅ .claude/settings.json（最基本的 deny 規則）
  之後視需要加 rules/ 和 skills/

加入第二個 AI？
  1. 新建 AGENTS.md，把 CLAUDE.md 的共同內容搬過去
  2. CLAUDE.md 改成：@AGENTS.md + Claude 特有設定
  3. 加對應 AI 的設定檔（GEMINI.md / copilot-instructions.md）

有多個前後端模組？
  ✅ .claude/rules/frontend.md（paths: tsx/ts）
  ✅ .claude/rules/backend.md（paths: java）
  → 各自的規則只在處理對應檔案時載入，節省 token

有重複執行的流程？
  ✅ .claude/skills/review-pr/SKILL.md
  ✅ .claude/skills/generate-test/SKILL.md
  → 標準化工作流程，/skill-name 直接觸發

有需要自動化的時機點？
  ✅ .claude/hooks/ + settings.json 的 hooks 設定
  → commit 前自動 lint、完成時發通知

有重複的側任務（搜資料、寫文件）？
  ✅ .claude/agents/（subagent）
  → 獨立 context 執行，不汙染主對話
```

---

## 八、.gitignore 必加項目

```gitignore
# Claude Code 個人設定（不 commit）
CLAUDE.local.md
.claude/settings.local.json

# Gemini 個人設定
.gemini/settings.json

# Auto Memory 在家目錄，本來就不在專案裡
# ~/.claude/projects/ → 不用加 gitignore

# Cursor 個人設定（可選）
.cursor/settings.json
```

---

## 九、給 Spring Boot + React 開發者的建議起點

**第一步（5 分鐘）：** 跑 `/init` 讓 Claude 自動生成基礎 CLAUDE.md

**第二步（10 分鐘）：** 加入這些最有用的設定

```
.claude/
├── settings.json          ← 加 deny: git push --force
├── rules/
│   ├── backend.md         ← Java 三層架構規則
│   └── frontend.md        ← React Query + Tailwind 規則
└── skills/
    ├── review-pr/         ← 每次 PR 都用這個
    │   └── SKILL.md
    └── generate-test/     ← 快速生成 JUnit/Vitest 測試
        └── SKILL.md
```

**第三步（視需要）：** 加入 Copilot 或 Cursor 支援時，再建立 AGENTS.md 統一規範

---

## 動手練習

1. 在你的 Spring Boot 專案跑 `/init`，看 Claude 自動生成什麼
2. 建立 `.claude/rules/backend.md`，加入三層架構規則，改幾行 Java 看看是否生效
3. 建立 `.claude/skills/review-pr/SKILL.md`，試試 `/review-pr`
4. 在 `settings.json` 加入禁止 `git push --force` 的 deny 規則
5. 如果你也用 Copilot，把規範搬到 `AGENTS.md`，測試兩個 AI 是否都遵循同樣規範
