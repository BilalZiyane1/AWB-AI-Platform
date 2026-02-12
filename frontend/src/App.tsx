import { useState, useCallback } from "react";
import { Conversation, ChatMessage } from "./types/chat";
import ChatComponent from "./components/ChatComponent";
import Sidebar from "./components/Sidebar";
import LoanAnalyzer from "./components/LoanAnalyzer";
import AuditLogs from "./components/AuditLogs";
import { Menu, Shield, Clock } from "lucide-react";

type View = "chat" | "loan-analyzer" | "audit-logs";

function generateId(): string {
  return crypto.randomUUID?.() ?? Math.random().toString(36).slice(2);
}

function newConversation(): Conversation {
  return {
    id: generateId(),
    title: "New Chat",
    messages: [],
    createdAt: new Date(),
  };
}

export default function App() {
  const [conversations, setConversations] = useState<Conversation[]>([
    newConversation(),
  ]);
  const [activeId, setActiveId] = useState(conversations[0].id);
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [view, setView] = useState<View>("chat");

  const activeConversation =
    conversations.find((c) => c.id === activeId) ?? conversations[0];

  /* ── Conversation CRUD ──────────────────────────────────────────────── */
  const handleNewChat = useCallback(() => {
    const conv = newConversation();
    setConversations((prev) => [conv, ...prev]);
    setActiveId(conv.id);
  }, []);

  const handleSelectConversation = useCallback((id: string) => {
    setActiveId(id);
    // Close sidebar on mobile
    if (window.innerWidth < 768) setSidebarOpen(false);
  }, []);

  const handleDeleteConversation = useCallback(
    (id: string) => {
      setConversations((prev) => {
        const next = prev.filter((c) => c.id !== id);
        if (next.length === 0) {
          const fresh = newConversation();
          setActiveId(fresh.id);
          return [fresh];
        }
        if (id === activeId) setActiveId(next[0].id);
        return next;
      });
    },
    [activeId]
  );

  /* ── Chat message updates ───────────────────────────────────────────── */
  const updateMessages = useCallback(
    (messages: ChatMessage[]) => {
      setConversations((prev) =>
        prev.map((c) => {
          if (c.id !== activeId) return c;
          const title =
            c.title === "New Chat" && messages.length > 0
              ? messages[0].content.slice(0, 40) +
                (messages[0].content.length > 40 ? "…" : "")
              : c.title;
          return { ...c, messages, title };
        })
      );
    },
    [activeId]
  );

  /* ── Render ─────────────────────────────────────────────────────────── */
  return (
    <div className="flex h-screen bg-gray-50 overflow-hidden">
      {/* Mobile overlay */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 bg-black/40 z-20 md:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <Sidebar
        conversations={conversations}
        activeId={activeId}
        isOpen={sidebarOpen}
        onNewChat={handleNewChat}
        onSelect={handleSelectConversation}
        onDelete={handleDeleteConversation}
        onClose={() => setSidebarOpen(false)}
      />

      {/* Main area */}
      <div className="flex flex-col flex-1 min-w-0">
        {/* Top bar */}
        <header className="flex items-center gap-3 px-4 py-3 border-b border-gray-200 bg-white shrink-0">
          <button
            onClick={() => setSidebarOpen(!sidebarOpen)}
            className="p-1.5 rounded-lg hover:bg-gray-100 transition md:hidden"
            aria-label="Toggle sidebar"
          >
            <Menu size={20} />
          </button>

          {/* AWB branding bar */}
          <div className="flex items-center gap-2 flex-1">
            <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-awb-gold-400 to-awb-red-400 flex items-center justify-center">
              <span className="text-white font-bold text-sm">AI</span>
            </div>
            <div>
              <h1 className="text-sm font-semibold text-gray-800 leading-tight">
                AWB AI Assistant
              </h1>
              <p className="text-[11px] text-gray-400 leading-tight">
                Powered by Llama 3.2
              </p>
            </div>
          </div>

          {/* View toggles */}
          <div className="flex items-center gap-1.5">
            <button
              onClick={() => setView(view === "loan-analyzer" ? "chat" : "loan-analyzer")}
              className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium transition ${
                view === "loan-analyzer"
                  ? "bg-awb-gold-400 text-white"
                  : "bg-gray-100 text-gray-600 hover:bg-gray-200"
              }`}
            >
              <Shield size={14} />
              <span className="hidden sm:inline">Loan Analyzer</span>
            </button>
            <button
              onClick={() => setView(view === "audit-logs" ? "chat" : "audit-logs")}
              className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium transition ${
                view === "audit-logs"
                  ? "bg-awb-gold-400 text-white"
                  : "bg-gray-100 text-gray-600 hover:bg-gray-200"
              }`}
            >
              <Clock size={14} />
              <span className="hidden sm:inline">Audit Trail</span>
            </button>
          </div>
        </header>

        {/* View content — all views stay mounted to preserve state */}
        <div className={`flex-1 min-h-0 ${view === "loan-analyzer" ? "" : "hidden"}`}>
          <LoanAnalyzer onBack={() => setView("chat")} />
        </div>
        <div className={`flex-1 min-h-0 ${view === "audit-logs" ? "" : "hidden"}`}>
          <AuditLogs onBack={() => setView("chat")} />
        </div>
        <div className={`flex-1 min-h-0 ${view === "chat" ? "flex flex-col" : "hidden"}`}>
          <ChatComponent
            conversation={activeConversation}
            onMessagesUpdate={updateMessages}
          />
        </div>
      </div>
    </div>
  );
}
