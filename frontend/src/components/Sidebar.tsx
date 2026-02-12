import { Conversation } from "../types/chat";
import {
  Plus,
  MessageSquare,
  Trash2,
  X,
  ChevronLeft,
} from "lucide-react";

interface Props {
  conversations: Conversation[];
  activeId: string;
  isOpen: boolean;
  onNewChat: () => void;
  onSelect: (id: string) => void;
  onDelete: (id: string) => void;
  onClose: () => void;
}

export default function Sidebar({
  conversations,
  activeId,
  isOpen,
  onNewChat,
  onSelect,
  onDelete,
  onClose,
}: Props) {
  return (
    <aside
      className={`
        fixed md:static inset-y-0 left-0 z-30
        flex flex-col w-72 bg-gray-900 text-gray-200
        transition-transform duration-300 ease-in-out
        ${isOpen ? "translate-x-0" : "-translate-x-full md:translate-x-0 md:w-0 md:overflow-hidden"}
      `}
    >
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-4 border-b border-gray-800">
        <div className="flex items-center gap-2">
          <div className="w-7 h-7 rounded-md bg-gradient-to-br from-awb-gold-400 to-awb-red-400 flex items-center justify-center">
            <span className="text-white text-xs font-bold">A</span>
          </div>
          <span className="font-semibold text-sm">AWB Chat</span>
        </div>
        <button
          onClick={onClose}
          className="p-1 rounded hover:bg-gray-800 transition md:hidden"
          aria-label="Close sidebar"
        >
          <X size={18} />
        </button>
      </div>

      {/* New chat button */}
      <div className="px-3 py-3">
        <button
          onClick={onNewChat}
          className="w-full flex items-center gap-2 px-3 py-2.5 rounded-lg 
                     border border-gray-700 hover:bg-gray-800 transition text-sm"
        >
          <Plus size={16} />
          New Chat
        </button>
      </div>

      {/* Conversation list */}
      <nav className="flex-1 overflow-y-auto px-3 space-y-0.5">
        {conversations.map((conv) => {
          const isActive = conv.id === activeId;
          return (
            <div
              key={conv.id}
              className={`group flex items-center gap-2 px-3 py-2.5 rounded-lg cursor-pointer transition text-sm
                ${isActive ? "bg-gray-800 text-white" : "hover:bg-gray-800/60 text-gray-400"}`}
              onClick={() => onSelect(conv.id)}
            >
              <MessageSquare size={14} className="shrink-0" />
              <span className="truncate flex-1">{conv.title}</span>
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  onDelete(conv.id);
                }}
                className="opacity-0 group-hover:opacity-100 p-1 rounded hover:bg-gray-700 transition"
                aria-label="Delete conversation"
              >
                <Trash2 size={13} />
              </button>
            </div>
          );
        })}
      </nav>

      {/* Footer */}
      <div className="px-4 py-3 border-t border-gray-800 text-xs text-gray-500">
        Attijariwafa Bank &copy; {new Date().getFullYear()}
      </div>
    </aside>
  );
}
