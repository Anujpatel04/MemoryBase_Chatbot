import { useEffect, useMemo, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";
import { Prism as SyntaxHighlighter } from "react-syntax-highlighter";
import { request, streamChat } from "../lib/api";

type Conversation = { id: number; title: string; created_at: string };

type Message = {
  role: "user" | "assistant";
  content: string;
  timestamp: string;
};

export default function Chat() {
  const userId = useMemo(() => {
    const existing = localStorage.getItem("user_id");
    if (existing) return existing;
    const generated =
      typeof crypto !== "undefined" && "randomUUID" in crypto
        ? `guest-${crypto.randomUUID()}`
        : `guest-${Date.now()}`;
    localStorage.setItem("user_id", generated);
    return generated;
  }, []);
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [activeSessionId, setActiveSessionId] = useState<string>(
    `${Date.now()}`
  );
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState("");
  const bottomRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    request<Conversation[]>(`/conversations?user_id=${encodeURIComponent(userId)}`)
      .then(setConversations)
      .catch(() => null);
  }, [userId]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isLoading]);

  const sidebarItems = useMemo(() => conversations.slice(0, 20), [conversations]);

  async function handleSend() {
    if (!input.trim()) return;
    setError("");
    const userMessage: Message = {
      role: "user",
      content: input.trim(),
      timestamp: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, userMessage]);
    setInput("");
    setIsLoading(true);

    let assistantMessage = "";
    try {
      await streamChat(
        { user_id: userId, session_id: activeSessionId, message: userMessage.content },
        (chunk) => {
          assistantMessage += chunk;
          setMessages((prev) => {
            const next = [...prev];
            const last = next[next.length - 1];
            if (last && last.role === "assistant") {
              last.content = assistantMessage;
              return [...next];
            }
            return [
              ...next,
              {
                role: "assistant",
                content: assistantMessage,
                timestamp: new Date().toISOString(),
              },
            ];
          });
        }
      );
    } catch (err: any) {
      setError(err.message);
    } finally {
      setIsLoading(false);
    }
  }

  function startNewConversation() {
    setActiveSessionId(`${Date.now()}`);
    setMessages([]);
  }

  return (
    <div className="flex h-screen">
      <aside className="w-72 border-r bg-white p-4">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold">Conversations</h2>
          <button
            className="text-sm text-slate-600"
            onClick={startNewConversation}
          >
            New
          </button>
        </div>
        <div className="space-y-2 overflow-y-auto h-[85vh]">
          {sidebarItems.map((conv) => (
            <div
              key={conv.id}
              className="rounded border px-3 py-2 text-sm text-slate-700"
            >
              {conv.title}
            </div>
          ))}
          {!sidebarItems.length && (
            <p className="text-sm text-slate-500">
              No conversations yet. Start a new chat.
            </p>
          )}
        </div>
      </aside>

      <main className="flex-1 flex flex-col">
        <header className="border-b p-4">
          <h1 className="text-xl font-semibold">Memory Chatbot</h1>
          <p className="text-sm text-slate-500">User ID: {userId}</p>
        </header>

        <div className="flex-1 overflow-y-auto p-6 space-y-4">
          {messages.map((msg, idx) => (
            <div
              key={idx}
              className={`max-w-2xl ${
                msg.role === "user" ? "ml-auto text-right" : "mr-auto"
              }`}
            >
              <div
                className={`inline-block rounded-lg px-4 py-2 text-sm ${
                  msg.role === "user"
                    ? "bg-slate-900 text-white"
                    : "bg-white border text-slate-900"
                }`}
              >
                <ReactMarkdown
                  components={{
                    code({ inline, className, children, ...props }) {
                      const match = /language-(\w+)/.exec(className || "");
                      return !inline && match ? (
                        <SyntaxHighlighter language={match[1]} PreTag="div" {...props}>
                          {String(children).replace(/\n$/, "")}
                        </SyntaxHighlighter>
                      ) : (
                        <code className="bg-slate-100 px-1 rounded" {...props}>
                          {children}
                        </code>
                      );
                    },
                  }}
                >
                  {msg.content}
                </ReactMarkdown>
              </div>
              <div className="text-xs text-slate-400 mt-1">
                {new Date(msg.timestamp).toLocaleTimeString()}
              </div>
            </div>
          ))}
          {isLoading && (
            <div className="text-sm text-slate-400">Assistant is typing...</div>
          )}
          <div ref={bottomRef} />
        </div>

        <footer className="border-t p-4">
          {error && <div className="text-sm text-red-600 mb-2">{error}</div>}
          <div className="flex gap-2">
            <input
              className="flex-1 border rounded px-3 py-2"
              placeholder="Ask a question..."
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter") handleSend();
              }}
            />
            <button
              className="bg-slate-900 text-white rounded px-4"
              onClick={handleSend}
              disabled={isLoading}
            >
              Send
            </button>
          </div>
        </footer>
      </main>
    </div>
  );
}
