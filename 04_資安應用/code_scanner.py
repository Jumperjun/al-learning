# -*- coding: utf-8 -*-
"""
AI 程式碼漏洞掃描器

用 Claude 分析 Python 程式碼，找出 OWASP Top 10 相關漏洞、
安全壞習慣、機密洩露風險，並給出具體修復建議。

執行方式：
    python code_scanner.py --file path/to/code.py
    python code_scanner.py --dir path/to/project/
    python code_scanner.py --file server.py --output report.md
"""

import sys
import argparse
import json
from pathlib import Path
from dataclasses import dataclass

sys.stdout.reconfigure(encoding="utf-8")

import anthropic
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / ".env")

SEVERITY_EMOJI = {"CRITICAL": "🔴", "HIGH": "🟠", "MEDIUM": "🟡", "LOW": "🔵", "INFO": "⚪"}


@dataclass
class Finding:
    severity: str
    category: str
    line: str
    description: str
    fix: str


def scan_file(client: anthropic.Anthropic, code: str, filename: str) -> list[Finding]:
    """用 Claude 掃描單一檔案的安全問題。"""

    message = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=3000,
        system=(
            "你是一個資深資安工程師，專門做程式碼安全審查。"
            "請用繁體中文回應，以 JSON 格式回傳發現的安全問題。"
            "只回傳 JSON，不要其他文字。"
        ),
        messages=[
            {
                "role": "user",
                "content": f"""分析以下 Python 程式碼的安全問題。

檔案：{filename}

```python
{code[:8000]}
```

請回傳 JSON 陣列，每個問題包含：
{{
  "severity": "CRITICAL|HIGH|MEDIUM|LOW|INFO",
  "category": "問題類別（例如：程式碼注入、機密洩露、輸入驗證等）",
  "line": "有問題的程式碼片段（15 字以內）",
  "description": "問題說明（一句話）",
  "fix": "具體修復建議（程式碼片段或說明）"
}}

常見要檢查的問題：
- eval()/exec() 執行使用者輸入
- SQL/命令/Path injection
- 硬編碼的密碼、API Key、token
- 不安全的反序列化（pickle.loads）
- 明文儲存敏感資料
- 不驗證的使用者輸入
- 過度的例外處理（except: pass）
- 不安全的 HTTP 請求（verify=False）
- 競態條件（race condition）

如果程式碼沒有問題，回傳空陣列 []。""",
            }
        ],
    )

    raw = message.content[0].text.strip()
    # 處理 Claude 可能包的 markdown code block
    if "```json" in raw:
        raw = raw.split("```json")[1].split("```")[0].strip()
    elif "```" in raw:
        raw = raw.split("```")[1].split("```")[0].strip()

    try:
        items = json.loads(raw)
        return [
            Finding(
                severity=item.get("severity", "INFO"),
                category=item.get("category", "未分類"),
                line=item.get("line", ""),
                description=item.get("description", ""),
                fix=item.get("fix", ""),
            )
            for item in items
        ]
    except json.JSONDecodeError:
        return [Finding("INFO", "解析錯誤", "", f"無法解析 AI 回應：{raw[:100]}", "")]


def format_report(results: dict[str, list[Finding]]) -> str:
    lines = ["# 程式碼安全掃描報告\n"]

    total = sum(len(findings) for findings in results.values())
    by_severity: dict[str, int] = {}
    for findings in results.values():
        for f in findings:
            by_severity[f.severity] = by_severity.get(f.severity, 0) + 1

    lines.append("## 摘要\n")
    lines.append(f"掃描檔案數：{len(results)}")
    lines.append(f"發現問題總數：{total}\n")

    for sev in ["CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"]:
        if sev in by_severity:
            emoji = SEVERITY_EMOJI[sev]
            lines.append(f"{emoji} {sev}：{by_severity[sev]} 個")

    lines.append("\n---\n")

    for filename, findings in results.items():
        lines.append(f"## {filename}\n")
        if not findings:
            lines.append("✅ 未發現安全問題\n")
            continue

        for f in sorted(findings, key=lambda x: ["CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"].index(x.severity)):
            emoji = SEVERITY_EMOJI.get(f.severity, "⚪")
            lines.append(f"### {emoji} [{f.severity}] {f.category}\n")
            if f.line:
                lines.append(f"**問題程式碼：** `{f.line}`\n")
            lines.append(f"**說明：** {f.description}\n")
            lines.append(f"**修復建議：** {f.fix}\n")

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="AI 驅動的 Python 程式碼安全掃描器")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--file", help="掃描單一 Python 檔案")
    group.add_argument("--dir", help="掃描目錄中所有 Python 檔案")
    parser.add_argument("--output", default=None, help="輸出 Markdown 報告路徑（選填）")
    parser.add_argument("--exclude", nargs="*", default=[], help="排除的檔名或目錄名")
    args = parser.parse_args()

    client = anthropic.Anthropic()
    results: dict[str, list[Finding]] = {}

    if args.file:
        path = Path(args.file)
        if not path.exists():
            print(f"❌ 找不到檔案：{path}")
            return
        files = [path]
    else:
        base = Path(args.dir)
        files = [
            p for p in base.rglob("*.py")
            if not any(excl in str(p) for excl in (args.exclude or []) + ["__pycache__", ".venv", "venv"])
        ]

    print(f"🔍 掃描 {len(files)} 個 Python 檔案...\n")

    for i, path in enumerate(files, 1):
        print(f"[{i}/{len(files)}] {path.name}...", end=" ", flush=True)
        try:
            code = path.read_text(encoding="utf-8", errors="replace")
            findings = scan_file(client, code, path.name)
            results[str(path)] = findings

            critical_high = [f for f in findings if f.severity in ("CRITICAL", "HIGH")]
            if not findings:
                print("✅ 無問題")
            elif critical_high:
                print(f"🔴 {len(critical_high)} 個高危問題，共 {len(findings)} 個")
            else:
                print(f"🟡 {len(findings)} 個問題")
        except Exception as e:
            print(f"❌ 錯誤：{e}")
            results[str(path)] = []

    report = format_report(results)

    if args.output:
        Path(args.output).write_text(report, encoding="utf-8")
        print(f"\n✅ 報告已儲存：{args.output}")
    else:
        print("\n" + "─" * 60)
        print(report)


if __name__ == "__main__":
    main()
