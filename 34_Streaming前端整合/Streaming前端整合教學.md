# Streaming 前端整合完整教學

讓 React UI 即時顯示 Claude 的輸出，不用等全部完成再顯示。
用 SSE（Server-Sent Events）把 Claude 的 streaming 回應推送到前端。

---

## 架構

```
React                Spring Boot           Claude API
  │                       │                     │
  │── POST /api/chat ───▶ │── streaming ───────▶│
  │                       │                     │
  │◀── SSE 事件流 ────────│◀── token by token ──│
  │（每個 token 立即顯示） │                     │
```

---

## 一、後端：Spring Boot SSE Controller

```java
// ChatController.java
@RestController
@RequestMapping("/api")
@CrossOrigin(origins = "http://localhost:3000")
public class ChatController {

    @Autowired
    private ClaudeService claudeService;

    @PostMapping(value = "/chat", produces = MediaType.TEXT_EVENT_STREAM_VALUE)
    public SseEmitter chat(@RequestBody ChatRequest request) {

        SseEmitter emitter = new SseEmitter(60_000L); // 60秒超時

        // 在背景執行緒執行，不阻塞
        CompletableFuture.runAsync(() -> {
            try {
                claudeService.streamResponse(request.getMessage(), emitter);
                emitter.complete();
            } catch (Exception e) {
                emitter.completeWithError(e);
            }
        });

        return emitter;
    }
}

// ChatRequest.java
public record ChatRequest(String message) {}
```

```java
// ClaudeService.java
@Service
public class ClaudeService {

    // 使用官方 Java SDK 或直接呼叫 HTTP API
    // 這裡示範直接呼叫 HTTP API

    @Value("${anthropic.api.key}")
    private String apiKey;

    public void streamResponse(String message, SseEmitter emitter) throws Exception {
        // 呼叫 Claude API（streaming）
        var client = HttpClient.newHttpClient();

        String body = """
            {
              "model": "claude-sonnet-4-6",
              "max_tokens": 1024,
              "stream": true,
              "messages": [{"role": "user", "content": "%s"}]
            }
            """.formatted(message.replace("\"", "\\\""));

        var request = HttpRequest.newBuilder()
            .uri(URI.create("https://api.anthropic.com/v1/messages"))
            .header("anthropic-version", "2023-06-01")
            .header("x-api-key", apiKey)
            .header("content-type", "application/json")
            .POST(HttpRequest.BodyPublishers.ofString(body))
            .build();

        // 處理 streaming 回應
        client.send(request, HttpResponse.BodyHandlers.ofLines()).body()
            .filter(line -> line.startsWith("data: "))
            .map(line -> line.substring(6))
            .filter(data -> !data.equals("[DONE]"))
            .forEach(data -> {
                try {
                    // 解析 SSE data，送給前端
                    var json = new ObjectMapper().readTree(data);
                    if (json.has("delta")) {
                        var text = json.at("/delta/text").asText();
                        if (!text.isEmpty()) {
                            emitter.send(SseEmitter.event()
                                .data(text)
                                .name("token"));
                        }
                    }
                } catch (Exception e) {
                    // 忽略解析錯誤
                }
            });
    }
}
```

---

## 二、後端：Python FastAPI（如果你用 Python）

```python
# main.py
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
import anthropic
import json

app = FastAPI()
client = anthropic.Anthropic()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/api/chat")
async def chat(request: dict):
    """Streaming 聊天 endpoint"""

    def generate():
        with client.messages.stream(
            model="claude-sonnet-4-6",
            max_tokens=1024,
            messages=[{"role": "user", "content": request["message"]}]
        ) as stream:
            for text in stream.text_stream:
                # SSE 格式
                yield f"data: {json.dumps({'text': text})}\n\n"

        yield "data: [DONE]\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}
    )
```

---

## 三、前端：React Hook

```tsx
// useClaudeStream.ts
import { useState, useCallback, useRef } from 'react';

interface UseClaudeStreamReturn {
  response: string;
  isLoading: boolean;
  error: string | null;
  sendMessage: (message: string) => void;
  stop: () => void;
}

export function useClaudeStream(apiUrl: string): UseClaudeStreamReturn {
  const [response, setResponse] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const abortControllerRef = useRef<AbortController | null>(null);

  const sendMessage = useCallback(async (message: string) => {
    // 重置狀態
    setResponse('');
    setError(null);
    setIsLoading(true);

    // 可取消的 fetch
    abortControllerRef.current = new AbortController();

    try {
      const res = await fetch(apiUrl, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message }),
        signal: abortControllerRef.current.signal,
      });

      if (!res.ok) throw new Error(`HTTP ${res.status}`);

      const reader = res.body!.getReader();
      const decoder = new TextDecoder();

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        const chunk = decoder.decode(value);
        const lines = chunk.split('\n');

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const data = line.slice(6);
            if (data === '[DONE]') break;

            try {
              const parsed = JSON.parse(data);
              // 支援 Spring Boot 格式或 FastAPI 格式
              const text = parsed.text || parsed;
              setResponse(prev => prev + text);
            } catch {
              // 忽略解析錯誤
            }
          }
        }
      }
    } catch (err: any) {
      if (err.name !== 'AbortError') {
        setError(err.message);
      }
    } finally {
      setIsLoading(false);
    }
  }, [apiUrl]);

  const stop = useCallback(() => {
    abortControllerRef.current?.abort();
    setIsLoading(false);
  }, []);

  return { response, isLoading, error, sendMessage, stop };
}
```

---

## 四、前端：Chat UI 元件

```tsx
// ChatBox.tsx
import React, { useState, useRef, useEffect } from 'react';
import { useClaudeStream } from './useClaudeStream';

interface Message {
  role: 'user' | 'assistant';
  content: string;
  isStreaming?: boolean;
}

const ChatBox: React.FC = () => {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const { response, isLoading, error, sendMessage, stop } = useClaudeStream(
    'http://localhost:8080/api/chat'
  );

  // 當 streaming 回應更新時，更新最後一條 assistant 訊息
  useEffect(() => {
    if (!response) return;
    setMessages(prev => {
      const last = prev[prev.length - 1];
      if (last?.role === 'assistant' && last.isStreaming) {
        return [...prev.slice(0, -1), { ...last, content: response }];
      }
      return prev;
    });
  }, [response]);

  // 完成後移除 streaming 標記
  useEffect(() => {
    if (!isLoading && response) {
      setMessages(prev => {
        const last = prev[prev.length - 1];
        if (last?.isStreaming) {
          return [...prev.slice(0, -1), { ...last, isStreaming: false }];
        }
        return prev;
      });
    }
  }, [isLoading]);

  // 自動滾到底部
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleSend = () => {
    if (!input.trim() || isLoading) return;

    const userMessage = input.trim();
    setInput('');

    // 加入使用者訊息
    setMessages(prev => [...prev, { role: 'user', content: userMessage }]);

    // 加入 AI 回覆的佔位訊息
    setMessages(prev => [...prev, { role: 'assistant', content: '', isStreaming: true }]);

    sendMessage(userMessage);
  };

  return (
    <div className="flex flex-col h-screen max-w-2xl mx-auto p-4">
      {/* 訊息列表 */}
      <div className="flex-1 overflow-y-auto space-y-4 mb-4">
        {messages.map((msg, i) => (
          <div key={i} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
            <div className={`max-w-[80%] rounded-lg p-3 ${
              msg.role === 'user'
                ? 'bg-blue-500 text-white'
                : 'bg-gray-100 text-gray-900'
            }`}>
              {msg.content}
              {msg.isStreaming && <span className="animate-pulse">▋</span>}
            </div>
          </div>
        ))}
        {error && <div className="text-red-500 text-center">{error}</div>}
        <div ref={messagesEndRef} />
      </div>

      {/* 輸入區 */}
      <div className="flex gap-2">
        <input
          type="text"
          value={input}
          onChange={e => setInput(e.target.value)}
          onKeyDown={e => e.key === 'Enter' && handleSend()}
          placeholder="輸入訊息..."
          className="flex-1 border rounded-lg px-4 py-2 focus:outline-none focus:ring-2"
        />
        {isLoading ? (
          <button onClick={stop} className="px-4 py-2 bg-red-500 text-white rounded-lg">
            停止
          </button>
        ) : (
          <button onClick={handleSend} className="px-4 py-2 bg-blue-500 text-white rounded-lg">
            送出
          </button>
        )}
      </div>
    </div>
  );
};

export default ChatBox;
```

---

## 動手練習

1. 用 FastAPI 建立 `/api/chat` SSE endpoint
2. 在 React 中使用 `useClaudeStream` hook，建立一個簡單的聊天 UI
3. 加入「停止生成」功能（`AbortController`）
