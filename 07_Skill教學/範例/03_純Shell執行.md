# 範例 03：純 Shell 執行（不叫 Claude）

**概念**：`disable-model-invocation: true` 讓 skill 直接執行 shell 指令，
完全不呼叫 Claude API，速度最快，成本為零。

---

## 完整範例

**`.claude/skills/run-tests/SKILL.md`**：

```markdown
---
description: 執行 pytest 並顯示結果
disable-model-invocation: true
---

python -m pytest --tb=short -q
```

**用法**：
```
/run-tests
```

效果：直接在終端執行 pytest，沒有任何 Claude 處理過程。

---

## 更多實用範例

### 格式化 + lint（鏈式指令）
```markdown
---
description: 執行 black 格式化和 flake8 檢查
disable-model-invocation: true
---

black . && flake8 --max-line-length 100 .
```

### 安裝依賴
```markdown
---
description: 安裝所有專案依賴
disable-model-invocation: true
---

pip install -r requirements.txt
```

### Windows PowerShell 指令
```markdown
---
description: 顯示 Python 環境資訊
disable-model-invocation: true
shell: powershell
---

python --version; pip --version; python -c "import sys; print(sys.executable)"
```

### 接收參數的純 shell skill
```markdown
---
description: 執行單一測試檔案
argument-hint: <測試檔案路徑>
disable-model-invocation: true
---

python -m pytest $ARGUMENTS -v
```

用法：`/run-test 04_資安應用/test_scanner.py`

---

## 什麼時候用純 Shell Skill？

| 情況 | 用 disable-model-invocation |
|------|----------------------------|
| 重複執行固定指令（測試、lint）| ✅ |
| 需要 Claude 分析結果 | ❌ 用一般 skill |
| 指令很短、結果固定 | ✅ |
| 需要根據輸出做決策 | ❌ 用一般 skill |

---

## 和直接在終端打指令有什麼差別？

1. **不需要記指令**：`/run-tests` 比 `python -m pytest --tb=short -q` 好記
2. **團隊共享**：`.claude/skills/` commit 進 git，所有人用一樣的指令
3. **可帶 context**：其他 skill 可以先叫 `/run-tests`，再讓 Claude 分析結果
