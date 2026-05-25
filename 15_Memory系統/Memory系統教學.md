# Memory 系統完整教學

Claude Code 每次開新 session 都是空白 context。
Memory 系統是讓 Claude「記住東西」的機制。

---

## 兩套機制對照

| | CLAUDE.md | Auto Memory |
|--|-----------|-------------|
| **誰寫** | 你 | Claude 自己 |
| **內容** | 規則、規格、架構說明 | Claude 學到的習慣、指令、心得 |
| **範圍** | 個人 / 專案 / 組織 | 每個 repo 各自一份 |
| **何時載入** | 每次 session 開始 | 每次 session 開始（前 200 行） |
| **適合放** | 「永遠要遵守的規定」 | 「Claude 觀察到的你的習慣」 |

---

## 一、CLAUDE.md

### 檔案位置與優先順序

```
優先順序（低 → 高，高的後讀，最後讀到的優先）：

1. 組織層級（IT 部署，所有人共用）
   Windows: C:\Program Files\ClaudeCode\CLAUDE.md

2. 個人層級（你所有專案都適用）
   ~/.claude/CLAUDE.md

3. 專案層級（整個團隊共用，commit 進 git）
   ./CLAUDE.md  或  ./.claude/CLAUDE.md

4. 個人+專案層級（只有你，不 commit）
   ./CLAUDE.local.md  ← 加進 .gitignore！
```

### 什麼時候要加到 CLAUDE.md

加的時機：
- Claude 同樣的錯誤犯了第二次
- Code review 發現 Claude 應該要知道的事
- 你上次說過、這次又要重說的東西
- 新同事入職需要的背景知識

**不要放：**
- 多步驟流程（放 Skill）
- 只有某些檔案才需要的規則（放 .claude/rules/）

### 寫出有效的 CLAUDE.md

```markdown
# ✅ 好的寫法（具體、可驗證）
- 縮排用 2 空格，不用 Tab
- 執行 `npm test` 再 commit
- API handler 放在 src/api/handlers/ 底下

# ❌ 壞的寫法（模糊）
- 請把程式碼格式化好
- 記得測試
- 保持檔案整齊
```

**目標：每個 CLAUDE.md 控制在 200 行以內。**
超過就用 `.claude/rules/` 分拆。

### @import 語法

```markdown
<!-- CLAUDE.md 裡可以引用其他檔案 -->
專案架構見 @README.md
npm 指令見 @package.json
測試規範見 @docs/testing-guide.md
```

引用的檔案在 session 啟動時一起載入 context。

---

## 二、CLAUDE.local.md（個人私用設定）

```markdown
# CLAUDE.local.md（加進 .gitignore，不 commit）

本地測試 URL: http://localhost:8080
我的測試帳號: test@example.com
偏好：寫完先跑 lint，確認沒錯再問我
```

場景：
- 本地環境的 URL、port
- 你的個人偏好（不想強加給整個團隊）
- 暫時性的 debug 指示

---

## 三、.claude/rules/（分類管理規則）

大專案時，把 CLAUDE.md 拆成多個主題檔案：

```
.claude/
└── rules/
    ├── code-style.md     ← 一般都載入
    ├── testing.md        ← 一般都載入
    ├── api-design.md     ← 只有改 API 檔案時才載入 ← 重點！
    └── frontend/
        └── react.md      ← 只有改 React 檔案時才載入
```

### 路徑特定規則（超好用）

```markdown
---
paths:
  - "src/api/**/*.ts"
  - "src/api/**/*.java"
---

# API 設計規則

- 所有 endpoint 必須加 input validation
- 錯誤回應統一格式：{ code, message, data }
- 必須加 OpenAPI 文件註解
```

只有當 Claude 在讀取 `src/api/` 底下的檔案時，這份規則才進 context。
**好處：節省 token，減少不相關的噪音。**

```markdown
---
paths:
  - "**/*.test.ts"
  - "**/*.spec.ts"
  - "src/__tests__/**"
---

# 測試規則

- 用 Jest + React Testing Library
- 每個 component 至少一個 snapshot test
- mock 外部 API 呼叫
```

### Glob 模式對照

| 模式 | 匹配 |
|------|------|
| `**/*.ts` | 所有 TypeScript 檔案 |
| `src/**/*` | src/ 底下所有檔案 |
| `*.md` | 根目錄的 Markdown |
| `src/components/*.tsx` | 特定資料夾的 React 元件 |
| `**/*.{ts,tsx}` | 同時匹配 ts 和 tsx |

---

## 四、Auto Memory（Claude 自己記筆記）

### 儲存位置

```
~/.claude/projects/<repo名稱>/memory/
├── MEMORY.md          ← 索引，每次 session 自動載入（前 200 行）
├── debugging.md       ← Claude 記下來的 debug 心得
├── api-conventions.md ← Claude 觀察到你的 API 習慣
└── build-commands.md  ← Claude 學到的建置指令
```

### 如何觸發

```
你說：「記住，我們的 API 統一用 camelCase，不用 snake_case」
→ Claude 自動寫進 MEMORY.md

你說：「這個 bug 是因為 async/await 沒有處理 exception」
→ Claude 記進 debugging.md

你糾正 Claude 兩次同樣的錯誤
→ Claude 自動記下來，下次不再犯
```

### 管理 Auto Memory

```
在 Claude Code 裡輸入：
/memory
```

會顯示：
- 所有已載入的 CLAUDE.md 清單
- Auto Memory 開關
- 點擊可直接開啟編輯

手動關閉：
```json
// .claude/settings.json
{
  "autoMemoryEnabled": false
}
```

---

## 五、HTML 註解（只給人看，不消耗 token）

```markdown
<!-- 這是給維護者的備忘，Claude 看不到，不佔 token -->

## Claude 的規則

- 使用 TypeScript strict mode
- 函數超過 50 行要拆分
```

---

## 六、實際專案範例（React + Java 開發者）

### ./CLAUDE.md（提交進 git）

```markdown
# 專案規範

## 技術棧
- 前端：React 18 + TypeScript + Tailwind CSS
- 後端：Java 17 + Spring Boot 3
- 測試：Jest（前端）、JUnit 5（後端）

## 程式碼規範
- 縮排：2 空格（前端）、4 空格（後端）
- 命名：camelCase（JS/TS）、camelCase（Java 變數/方法）
- 函數超過 50 行考慮拆分

## 開發流程
- commit 前執行 `npm run lint && npm test`（前端）
- commit 前執行 `mvn test`（後端）

## 專案架構
- React components: src/components/
- API handlers: src/api/
- Spring controllers: src/main/java/.../controller/
- Spring services: src/main/java/.../service/
```

### ./CLAUDE.local.md（加進 .gitignore）

```markdown
# 我的本地設定

本地 API URL: http://localhost:8080
本地前端: http://localhost:3000
測試資料庫: localhost:5432/myapp_test

個人偏好：
- 改完 React component 先跑 npm run build 確認沒 TS 錯誤
- 喜歡用 optional chaining (?.) 而不是 &&
```

### .claude/rules/react.md

```markdown
---
paths:
  - "src/**/*.tsx"
  - "src/**/*.jsx"
---

# React 規則

- 優先用 functional component + hooks，不用 class component
- useEffect 的 dependency array 要完整列出
- 避免直接操作 DOM，用 ref
- props 要定義 TypeScript interface
```

### .claude/rules/java-api.md

```markdown
---
paths:
  - "src/main/java/**/*Controller.java"
  - "src/main/java/**/*Service.java"
---

# Java API 規則

- Controller 只做路由，邏輯放 Service
- Service 方法要加 @Transactional（有資料庫操作時）
- 參數驗證用 @Valid + Bean Validation 註解
- 統一回傳 ResponseEntity<ApiResponse<T>>
```

---

## 七、常見問題

### Claude 沒有照 CLAUDE.md 做？

1. 輸入 `/memory` 確認檔案有被載入
2. 規則太模糊 → 改得更具體
3. 有衝突的規則 → 找出並移除其中一個
4. 這個行為需要「強制執行」→ 改用 Hook（CLAUDE.md 只是建議，Hook 是強制）

### CLAUDE.md 太大了？

- 超過 200 行就拆進 `.claude/rules/`
- 用 `paths` 讓規則只在需要時載入
- 用 `@import` 把大段說明移到獨立檔案

### /compact 之後規則消失？

- 根目錄的 CLAUDE.md 會在 compact 後重新注入 ✅
- 子目錄的 CLAUDE.md 要等 Claude 再次讀取那個目錄的檔案才會重載

---

## 動手練習

1. 在你的專案建立 `CLAUDE.md`，寫入 3 條你最常重複說的規則
2. 建立 `CLAUDE.local.md`，記下你的本地環境設定，加進 `.gitignore`
3. 建立 `.claude/rules/`，把「只有改 API 時才需要的規則」移進去，加上 `paths` 限制
4. 對話中說「記住，我喜歡用 const 而不是 let」，然後輸入 `/memory` 看 Auto Memory 是否有記錄
