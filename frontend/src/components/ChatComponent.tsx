import { useState, useRef, useEffect, useCallback, FormEvent } from "react";
import { Conversation, ChatMessage } from "../types/chat";
import MessageBubble from "./MessageBubble";
import { Send, Square, Sparkles } from "lucide-react";

interface Props {
  conversation: Conversation;
  onMessagesUpdate: (messages: ChatMessage[]) => void;
}

const API_URL = "/chat"; // proxied by Vite → http://localhost:8000

function generateId(): string {
  return crypto.randomUUID?.() ?? Math.random().toString(36).slice(2);
}

export default function ChatComponent({ conversation, onMessagesUpdate }: Props) {
  const [input, setInput] = useState("");
  const [isStreaming, setIsStreaming] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);
  const abortRef = useRef<AbortController | null>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const messages = conversation.messages;

  /* ── Auto-scroll ────────────────────────────────────────────────────── */
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  /* ── Auto-resize textarea ───────────────────────────────────────────── */
  useEffect(() => {
    const el = textareaRef.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = Math.min(el.scrollHeight, 200) + "px";
  }, [input]);

  /* ── Stop streaming ─────────────────────────────────────────────────── */
  const stopStreaming = useCallback(() => {
    abortRef.current?.abort();
    setIsStreaming(false);
  }, []);

  /* ── Send message ───────────────────────────────────────────────────── */
  const sendMessage = useCallback(
    async (e?: FormEvent) => {
      e?.preventDefault();
      const text = input.trim();
      if (!text || isStreaming) return;

      const userMsg: ChatMessage = {
        id: generateId(),
        role: "user",
        content: text,
        timestamp: new Date(),
      };

      const assistantMsg: ChatMessage = {
        id: generateId(),
        role: "assistant",
        content: "",
        timestamp: new Date(),
      };

      const updatedMessages = [...messages, userMsg, assistantMsg];
      onMessagesUpdate(updatedMessages);
      setInput("");
      setIsStreaming(true);

      const controller = new AbortController();
      abortRef.current = controller;

      try {
        const history = [...messages, userMsg].map((m) => ({
          role: m.role,
          content: m.content,
        }));

        const res = await fetch(API_URL, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ prompt: text, history: history.slice(0, -1) }),
          signal: controller.signal,
        });

        if (!res.ok) throw new Error(`Server error ${res.status}`);

        const reader = res.body?.getReader();
        const decoder = new TextDecoder();
        let accumulated = "";

        if (reader) {
          let buffer = "";
          while (true) {
            const { done, value } = await reader.read();
            if (done) break;

            buffer += decoder.decode(value, { stream: true });
            const lines = buffer.split("\n");
            buffer = lines.pop() ?? "";

            for (const line of lines) {
              const trimmed = line.trim();
              if (!trimmed.startsWith("data: ")) continue;
              const payload = trimmed.slice(6);
              if (payload === "[DONE]") break;

              try {
                const parsed = JSON.parse(payload);
                if (parsed.error) throw new Error(parsed.error);
                if (parsed.token) {
                  accumulated += parsed.token;
                  // Update the last assistant message in place
                  const next = [...updatedMessages];
                  next[next.length - 1] = {
                    ...assistantMsg,
                    content: accumulated,
                  };
                  onMessagesUpdate(next);
                }
              } catch {
                // Skip malformed SSE frames
              }
            }
          }
        }
      } catch (err: unknown) {
        if (err instanceof DOMException && err.name === "AbortError") {
          // User cancelled — keep whatever was streamed
        } else {
          const errorContent =
            "Sorry, I encountered an error. Please check that the backend and Ollama are running.";
          const next = [...updatedMessages];
          next[next.length - 1] = {
            ...assistantMsg,
            content: errorContent,
          };
          onMessagesUpdate(next);
        }
      } finally {
        setIsStreaming(false);
      }
    },
    [input, isStreaming, messages, onMessagesUpdate]
  );

  /* ── Key handler ────────────────────────────────────────────────────── */
  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  /* ── Empty state ────────────────────────────────────────────────────── */
  const isEmpty = messages.length === 0;

  return (
    <div className="flex flex-col flex-1 min-h-0">
      {/* Messages area */}
      <div className="flex-1 overflow-y-auto px-4 py-6">
        {isEmpty ? (
          <div className="flex flex-col items-center justify-center h-full text-center px-4">
            <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-awb-gold-400 to-awb-red-400 flex items-center justify-center mb-5 shadow-lg">
              <Sparkles className="text-white" size={32} />
            </div>
            <h2 className="text-2xl font-semibold text-gray-800 mb-2">
              Welcome to AWB AI Assistant
            </h2>
            <p className="text-gray-500 max-w-md text-sm leading-relaxed">
              Ask me anything — I can help with analysis, writing, coding,
              brainstorming, and much more.
            </p>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 mt-8 w-full max-w-lg">
              {[
                "Explain the latest financial regulations",
                "Help me draft a professional email",
                "Summarize a complex document",
                "Write a Python script for data analysis",
              ].map((suggestion) => (
                <button
                  key={suggestion}
                  onClick={() => {
                    setInput(suggestion);
                    textareaRef.current?.focus();
                  }}
                  className="text-left px-4 py-3 rounded-xl border border-gray-200 
                             hover:border-awb-gold-400 hover:bg-awb-gold-50 
                             text-sm text-gray-600 transition-all"
                >
                  {suggestion}
                </button>
              ))}
            </div>
          </div>
        ) : (
          <div className="max-w-3xl mx-auto space-y-1">
            {messages.map((msg) => (
              <MessageBubble key={msg.id} message={msg} />
            ))}
            {isStreaming &&
              messages[messages.length - 1]?.content === "" && (
                <div className="flex items-center gap-2 py-4 px-4 text-gray-400 text-sm">
                  <div className="flex gap-1">
                    <span className="w-2 h-2 bg-awb-gold-400 rounded-full animate-bounce [animation-delay:0ms]" />
                    <span className="w-2 h-2 bg-awb-gold-400 rounded-full animate-bounce [animation-delay:150ms]" />
                    <span className="w-2 h-2 bg-awb-gold-400 rounded-full animate-bounce [animation-delay:300ms]" />
                  </div>
                  Thinking…
                </div>
              )}
            <div ref={bottomRef} />
          </div>
        )}
      </div>

      {/* Input area */}
      <div className="shrink-0 border-t border-gray-200 bg-white px-4 py-3">
        <form
          onSubmit={sendMessage}
          className="max-w-3xl mx-auto flex items-end gap-2"
        >
          <div className="flex-1 relative">
            <textarea
              ref={textareaRef}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Type a message…"
              rows={1}
              disabled={isStreaming}
              className="w-full resize-none rounded-xl border border-gray-300 
                         px-4 py-3 pr-12 text-sm leading-relaxed
                         focus:outline-none focus:ring-2 focus:ring-awb-gold-400 
                         focus:border-transparent disabled:opacity-60
                         placeholder:text-gray-400 transition"
            />
          </div>

          {isStreaming ? (
            <button
              type="button"
              onClick={stopStreaming}
              className="shrink-0 p-3 rounded-xl bg-awb-red-400 text-white 
                         hover:bg-awb-red-500 transition shadow-sm"
              aria-label="Stop generating"
            >
              <Square size={18} />
            </button>
          ) : (
            <button
              type="submit"
              disabled={!input.trim()}
              className="shrink-0 p-3 rounded-xl bg-awb-gold-400 text-white 
                         hover:bg-awb-gold-500 transition shadow-sm
                         disabled:opacity-40 disabled:cursor-not-allowed"
              aria-label="Send message"
            >
              <Send size={18} />
            </button>
          )}
        </form>
        <p className="text-center text-[11px] text-gray-400 mt-2">
          AWB AI may produce inaccurate information. Verify important details.
        </p>
      </div>
    </div>
  );
}
