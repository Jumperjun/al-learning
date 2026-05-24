# -*- coding: utf-8 -*-
"""
機密資料掃描器

掃描程式碼和設定檔中硬編碼的 API Key、密碼、token 等敏感資訊。
支援純規則式掃描（不需 API）和 AI 輔助確認（減少誤報）。

執行方式：
    python secret_scanner.py --dir ../           # 掃描整個專案
    python secret_scanner.py --file config.py    # 掃描單一檔案
    python secret_scanner.py --dir ../ --ai      # 加上 AI 確認，減少誤報
"""

import sys
import re
import argparse
from pathlib import Path
from dataclasses import dataclass

sys.stdout.reconfigure(encoding="utf-8")

# ── 機密偵測規則 ────────────────────────────────────────────────────────────────

@dataclass
class SecretPattern:
    name: str
    pattern: re.Pattern
    severity: str
    example: str  # 安全的範例值，用於說明


SECRET_PATTERNS = [
    SecretPattern(
        "Anthropic API Key",
        re.compile(r'\bsk-ant-[a-zA-Z0-9\-_]{20,}'),
        "CRITICAL",
        "sk-ant-api03-xxxxxxxx",
    ),
    SecretPattern(
        "OpenAI API Key",
        re.compile(r'\bsk-[a-zA-Z0-9]{20,}'),
        "CRITICAL",
        "sk-xxxxxxxxxxxxxxxx",
    ),
    SecretPattern(
        "AWS Access Key ID",
        re.compile(r'\b(AKIA|AGPA|AROA|AIPA|ANPA|ANVA|ASIA)[A-Z0-9]{16}\b'),
        "CRITICAL",
        "AKIAIOSFODNN7EXAMPLE",
    ),
    SecretPattern(
        "AWS Secret Key",
        re.compile(r'(?i)aws.{0,20}secret.{0,20}[=:]\s*["\']?[A-Za-z0-9/+=]{40}["\']?'),
        "CRITICAL",
        "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
    ),
    SecretPattern(
        "GitHub Token",
        re.compile(r'\b(ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9_]{36,}'),
        "CRITICAL",
        "ghp_xxxxxxxxxxxxxxxxxxxx",
    ),
    SecretPattern(
        "Generic API Key（高可信度）",
        re.compile(r'(?i)(?:api[_-]?key|apikey)\s*[=:]\s*["\']([A-Za-z0-9\-_]{20,})["\']'),
        "HIGH",
        'api_key = "your_key_here"',
    ),
    SecretPattern(
        "Password in code",
        re.compile(r'(?i)(?:password|passwd|pwd)\s*[=:]\s*["\']([^"\']{6,})["\']'),
        "HIGH",
        'password = "secret123"',
    ),
    SecretPattern(
        "Database connection string",
        re.compile(r'(?i)(?:postgresql|mysql|mongodb)://[^/\s]+:[^@\s]+@'),
        "HIGH",
        "postgresql://user:password@host/db",
    ),
    SecretPattern(
        "Private Key header",
        re.compile(r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----'),
        "CRITICAL",
        "-----BEGIN PRIVATE KEY-----",
    ),
    SecretPattern(
        "JWT Token",
        re.compile(r'eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}'),
        "MEDIUM",
        "eyJhbGciOiJIUzI1NiJ9...",
    ),
    SecretPattern(
        "Jira API Token（可能）",
        re.compile(r'(?i)jira.{0,20}token\s*[=:]\s*["\']([A-Za-z0-9]{20,})["\']'),
        "HIGH",
        'jira_token = "ATATxxxxxxxx"',
    ),
]

# 忽略這些：常見的假陽性（測試值、範例值）
FALSE_POSITIVE_PATTERNS = [
    re.compile(r'(?i)(example|sample|placeholder|your[_-]?(?:key|token|password)|xxx+|test|dummy|fake)', re.IGNORECASE),
    re.compile(r'(?i)env\.get|os\.environ|getenv|\$\{|<YOUR_'),
]

# 這些檔案/目錄跳過不掃描
SKIP_PATTERNS = [
    "__pycache__", ".venv", "venv", ".git", "node_modules",
    ".env.example", "concepts.md", "README.md",
]


@dataclass
class SecretFinding:
    file: str
    line_number: int
    line_content: str
    secret_type: str
    severity: str
    masked_value: str


def is_false_positive(line: str) -> bool:
    return any(p.search(line) for p in FALSE_POSITIVE_PATTERNS)


def scan_content(content: str, filename: str) -> list[SecretFinding]:
    findings = []
    for i, line in enumerate(content.splitlines(), 1):
        # 跳過注釋行
        stripped = line.strip()
        if stripped.startswith("#") or stripped.startswith("//"):
            continue

        for sp in SECRET_PATTERNS:
            match = sp.pattern.search(line)
            if match and not is_false_positive(line):
                matched = match.group(0)
                # 遮罩實際值
                if len(matched) > 8:
                    masked = matched[:4] + "*" * (len(matched) - 8) + matched[-4:]
                else:
                    masked = "***"

                findings.append(SecretFinding(
                    file=filename,
                    line_number=i,
                    line_content=line.strip()[:100],
                    secret_type=sp.name,
                    severity=sp.severity,
                    masked_value=masked,
                ))
    return findings


def ai_verify_findings(findings: list[SecretFinding]) -> list[SecretFinding]:
    """用 Claude 確認是否為真正的機密洩露，減少誤報。需要 Anthropic API。"""
    if not findings:
        return []

    try:
        import anthropic
        from dotenv import load_dotenv
        load_dotenv(Path(__file__).parent.parent / ".env")
        client = anthropic.Anthropic()
    except Exception:
        print("⚠️  無法載入 Anthropic client，跳過 AI 確認")
        return findings

    confirmed = []
    for f in findings:
        message = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=100,
            system="你是一個程式碼安全審查員。只回答 true 或 false。",
            messages=[{
                "role": "user",
                "content": (
                    f"這行程式碼是否包含真實的機密資料（API key、密碼等），"
                    f"而非範例值或佔位符？\n\n{f.line_content}\n\n"
                    f"只回答 true 或 false。"
                ),
            }],
        )
        answer = message.content[0].text.strip().lower()
        if "true" in answer:
            confirmed.append(f)

    return confirmed


def format_findings(findings: list[SecretFinding]) -> str:
    if not findings:
        return "✅ 未發現硬編碼的機密資料"

    lines = [f"⚠️  發現 {len(findings)} 個潛在的機密洩露：\n"]
    severity_order = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}
    sorted_findings = sorted(findings, key=lambda x: severity_order.get(x.severity, 99))

    for f in sorted_findings:
        emoji = {"CRITICAL": "🔴", "HIGH": "🟠", "MEDIUM": "🟡"}.get(f.severity, "🔵")
        lines.append(f"{emoji} [{f.severity}] {f.secret_type}")
        lines.append(f"   檔案：{f.file}:{f.line_number}")
        lines.append(f"   內容：{f.line_content}")
        lines.append(f"   偵測值：{f.masked_value}")
        lines.append("")

    lines.append("─" * 60)
    lines.append("修復建議：")
    lines.append("1. 立即將機密從程式碼移除")
    lines.append("2. 將機密放入 .env 檔案，並確認 .env 在 .gitignore 中")
    lines.append("3. 如果已 commit，需要撤銷並更換機密（git history 也要清理）")
    lines.append("4. 使用環境變數：os.getenv('API_KEY')")

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="程式碼機密資料掃描器")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--file", help="掃描單一檔案")
    group.add_argument("--dir", help="掃描目錄")
    parser.add_argument("--ai", action="store_true", help="用 AI 確認，減少誤報（需要 API key）")
    parser.add_argument("--output", help="輸出到檔案")
    args = parser.parse_args()

    all_findings: list[SecretFinding] = []

    if args.file:
        path = Path(args.file)
        if not path.exists():
            print(f"❌ 找不到：{path}")
            return
        files = [path]
    else:
        base = Path(args.dir)
        files = [
            p for p in base.rglob("*")
            if p.is_file()
            and not any(skip in str(p) for skip in SKIP_PATTERNS)
            and p.suffix in (".py", ".js", ".ts", ".json", ".yaml", ".yml", ".env", ".cfg", ".ini", ".toml", ".sh")
        ]

    print(f"🔍 掃描 {len(files)} 個檔案...\n")

    for path in files:
        try:
            content = path.read_text(encoding="utf-8", errors="replace")
            findings = scan_content(content, str(path.relative_to(Path(args.dir)) if args.dir else path))
            all_findings.extend(findings)
        except Exception:
            continue

    if args.ai and all_findings:
        print(f"🤖 用 AI 確認 {len(all_findings)} 個發現，減少誤報...")
        all_findings = ai_verify_findings(all_findings)

    report = format_findings(all_findings)

    if args.output:
        Path(args.output).write_text(report, encoding="utf-8")
        print(f"✅ 報告已儲存：{args.output}")
    else:
        print(report)

    # 如果有 CRITICAL 問題，以非零退出碼退出（方便 CI/CD 使用）
    if any(f.severity == "CRITICAL" for f in all_findings):
        sys.exit(1)


if __name__ == "__main__":
    main()
