# Audio 處理完整教學（語音轉文字 + Claude 分析）

語音 → 文字（Whisper）→ Claude 分析
常見場景：會議記錄、客服錄音分析、語音命令、Podcast 摘要。

---

## 技術架構

```
音頻檔案
    ↓
[Whisper] — OpenAI 的語音辨識（STT）
    ↓ 文字稿
[Claude] — 分析、摘要、提取資訊
    ↓
結構化輸出（摘要、行動項目、情緒分析...）
```

> Claude 本身目前不直接接受音頻輸入。音頻要先用 Whisper 轉成文字再送給 Claude。

---

## 安裝

```bash
pip install openai anthropic python-dotenv
# 或用本地 Whisper（不需要 API key）：
pip install openai-whisper
```

---

## 一、語音轉文字（Whisper API）

```python
# -*- coding: utf-8 -*-
from openai import OpenAI
from pathlib import Path

whisper = OpenAI()  # 使用 OpenAI 的 Whisper API

def transcribe(audio_path: str, language: str = "zh") -> str:
    """把音頻檔案轉成文字"""
    with open(audio_path, "rb") as f:
        result = whisper.audio.transcriptions.create(
            model="whisper-1",
            file=f,
            language=language,   # "zh" = 中文，"en" = 英文
            response_format="verbose_json",  # 含時間戳記
            timestamp_granularities=["segment"]
        )

    return result.text

# 支援的音頻格式：mp3, mp4, m4a, wav, webm, ogg
transcript = transcribe("meeting_recording.mp3", language="zh")
print(transcript)
```

### 本地 Whisper（免費，不需 API key）

```python
import whisper

model = whisper.load_model("medium")  # tiny/base/small/medium/large

result = model.transcribe("meeting.mp3", language="zh")
print(result["text"])

# 帶時間戳記
for segment in result["segments"]:
    start = segment["start"]
    end = segment["end"]
    text = segment["text"]
    print(f"[{start:.1f}s - {end:.1f}s] {text}")
```

| 模型 | 速度 | 準確度 | 適合 |
|------|------|--------|------|
| tiny | 最快 | 低 | 快速測試 |
| base | 快 | 中 | 英文語音 |
| medium | 中 | 高 | **推薦（中文）**|
| large | 慢 | 最高 | 需要最高精確度 |

---

## 二、會議記錄自動化

```python
# -*- coding: utf-8 -*-
import anthropic
from pathlib import Path

client = anthropic.Anthropic()

def analyze_meeting(audio_path: str) -> dict:
    """完整的會議分析流程"""

    # 步驟 1：語音轉文字
    print("🎤 語音辨識中...")
    transcript = transcribe(audio_path, language="zh")
    print(f"文字稿長度：{len(transcript)} 字")

    # 步驟 2：讓 Claude 分析
    print("🤖 AI 分析中...")
    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=2000,
        system="""你是專業的會議記錄助理。
根據會議文字稿，提取結構化資訊。
輸出 JSON，格式如下：
{
  "summary": "會議摘要（3-5句話）",
  "participants_topics": ["討論主題1", "討論主題2"],
  "decisions": ["決定1", "決定2"],
  "action_items": [
    {"task": "任務說明", "owner": "負責人", "deadline": "截止日期或null"}
  ],
  "key_points": ["重點1", "重點2"],
  "follow_up_needed": true/false
}
只輸出 JSON，不要其他文字。""",
        messages=[{
            "role": "user",
            "content": f"會議文字稿：\n{transcript}"
        }]
    )

    import json
    analysis = json.loads(response.content[0].text)

    return {
        "transcript": transcript,
        "analysis": analysis
    }

def format_meeting_report(result: dict) -> str:
    """把分析結果格式化成 Markdown 報告"""
    a = result["analysis"]
    report = f"""# 會議記錄

## 摘要
{a['summary']}

## 討論主題
{chr(10).join(f'- {t}' for t in a['participants_topics'])}

## 決定事項
{chr(10).join(f'- {d}' for d in a['decisions'])}

## 行動項目
| 任務 | 負責人 | 截止日 |
|------|--------|--------|
{chr(10).join(f"| {item['task']} | {item['owner']} | {item['deadline'] or 'TBD'} |" for item in a['action_items'])}

## 重點摘要
{chr(10).join(f'- {p}' for p in a['key_points'])}
"""
    return report

# 使用
if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8")

    result = analyze_meeting("meeting.mp3")
    report = format_meeting_report(result)

    Path("meeting_report.md").write_text(report, encoding="utf-8")
    print("✅ 報告已儲存到 meeting_report.md")
```

---

## 三、長音頻處理（超過 25MB）

Whisper API 有 25MB 的大小限制，長錄音要先切段：

```python
# pip install pydub
from pydub import AudioSegment
import math

def split_audio(audio_path: str, chunk_minutes: int = 10) -> list[str]:
    """把長音頻切成多段"""
    audio = AudioSegment.from_file(audio_path)
    chunk_ms = chunk_minutes * 60 * 1000
    chunks = []

    for i in range(0, len(audio), chunk_ms):
        chunk = audio[i:i + chunk_ms]
        chunk_path = f"chunk_{i//chunk_ms}.mp3"
        chunk.export(chunk_path, format="mp3")
        chunks.append(chunk_path)

    return chunks

def transcribe_long_audio(audio_path: str) -> str:
    """處理超長音頻"""
    chunks = split_audio(audio_path)
    full_transcript = []

    for i, chunk in enumerate(chunks):
        print(f"處理第 {i+1}/{len(chunks)} 段...")
        text = transcribe(chunk)
        full_transcript.append(text)

    return " ".join(full_transcript)
```

---

## 四、即時語音命令

```python
# pip install pyaudio sounddevice numpy
import sounddevice as sd
import numpy as np
import wave, io

def record_voice(duration: int = 5, sample_rate: int = 16000) -> bytes:
    """錄製語音"""
    print(f"🎙️ 錄音中...（{duration} 秒）")
    audio_data = sd.rec(duration * sample_rate, samplerate=sample_rate,
                        channels=1, dtype="int16")
    sd.wait()

    buf = io.BytesIO()
    with wave.open(buf, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        wav.writeframes(audio_data.tobytes())

    return buf.getvalue()

def voice_command():
    """語音命令介面"""
    audio_bytes = record_voice(duration=5)

    # 轉文字
    audio_file = io.BytesIO(audio_bytes)
    audio_file.name = "command.wav"
    transcript = whisper.audio.transcriptions.create(
        model="whisper-1", file=audio_file, language="zh"
    ).text

    print(f"你說：{transcript}")

    # Claude 執行命令
    response = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=300,
        system="你是語音助理。根據語音指令執行相應操作。",
        messages=[{"role": "user", "content": transcript}]
    )
    print(f"AI：{response.content[0].text}")
```

---

## 動手練習

1. 錄製一段 3 分鐘的自我介紹，用 Whisper 轉成文字
2. 讓 Claude 根據文字稿生成你的個人簡介（Markdown 格式）
3. 建立一個自動會議記錄工具：上傳 mp3 → 輸出 Markdown 報告
