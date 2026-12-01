import React from "react";
import {
  BookOpen,
  FileText,
  Home,
  MessageSquarePlus,
  MessagesSquare,
  ShieldCheck,
  Trash2,
  X,
} from "lucide-react";

function formatShortTime(isoStr) {
  if (!isoStr) return "";
  const date = new Date(isoStr);
  return date.toLocaleDateString(undefined, { month: "short", day: "numeric" });
}

export default function Sidebar({
  isOpen,
  onClose,
  conversations,
  activeConversationId,
  onNewChat,
  onSelectConversation,
  onDeleteConversation,
  documents,
  onGoHome,
  onOpenAdmin,
  adminAuth,
}) {
  return (
    <>
      {/* Mobile backdrop */}
      {isOpen && (
        <div
          className="fixed inset-0 z-30 bg-slate-900/50 backdrop-blur-xs lg:hidden"
          onClick={onClose}
          aria-hidden="true"
        />
      )}

      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-72 flex-col bg-slate-900 text-slate-100 transition-transform duration-200 lg:static lg:translate-x-0 ${
          isOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        {/* Brand Header */}
        <div className="flex items-center justify-between border-b border-slate-800 px-4 py-4">
          <button
            type="button"
            onClick={onGoHome}
            className="flex items-center gap-2.5 text-left hover:opacity-90"
          >
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-indigo-600 text-white">
              <BookOpen className="h-4 w-4" />
            </div>
            <div>
              <p className="text-sm font-bold text-white">RuleBook AI</p>
              <p className="text-[11px] text-slate-400">Policy Knowledge Base</p>
            </div>
          </button>

          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-white lg:hidden"
            aria-label="Close sidebar"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {/* New Chat Button */}
        <div className="p-3">
          <button
            type="button"
            onClick={() => {
              onNewChat();
              onClose();
            }}
            className="flex w-full items-center justify-center gap-2 rounded-xl bg-indigo-600 px-3.5 py-2.5 text-sm font-semibold text-white shadow-xs transition hover:bg-indigo-500"
          >
            <MessageSquarePlus className="h-4 w-4" />
            <span>New Chat</span>
          </button>
        </div>

        {/* Scrollable Sections */}
        <div className="flex-1 space-y-5 overflow-y-auto px-3 pb-4">
          {/* Chat History */}
          <div>
            <div className="mb-2 flex items-center justify-between px-2">
              <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                Chat History
              </span>
              <span className="text-[11px] text-slate-500">{conversations.length}</span>
            </div>

            {conversations.length === 0 ? (
              <p className="rounded-lg px-2 py-2 text-xs text-slate-500">
                No saved conversations yet. Ask a policy question to start.
              </p>
            ) : (
              <ul className="space-y-1">
                {conversations.map((conv) => {
                  const isActive = conv.id === activeConversationId;
                  return (
                    <li key={conv.id} className="group relative">
                      <button
                        type="button"
                        onClick={() => {
                          onSelectConversation(conv.id);
                          onClose();
                        }}
                        className={`flex w-full items-start gap-2.5 rounded-lg px-2.5 py-2 pr-8 text-left text-xs transition ${
                          isActive
                            ? "bg-slate-800 text-white"
                            : "text-slate-300 hover:bg-slate-800/60 hover:text-white"
                        }`}
                      >
                        <MessagesSquare className="mt-0.5 h-3.5 w-3.5 shrink-0 text-indigo-400" />
                        <div className="min-w-0 flex-1">
                          <p className="truncate font-medium">{conv.title}</p>
                          <p className="mt-0.5 text-[10px] text-slate-400">
                            {conv.message_count} msgs • {formatShortTime(conv.updated_at)}
                          </p>
                        </div>
                      </button>
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          onDeleteConversation(conv.id);
                        }}
                        title="Delete chat"
                        className="absolute right-1.5 top-2 rounded p-1 text-slate-500 opacity-0 transition hover:bg-slate-700 hover:text-rose-400 group-hover:opacity-100 focus:opacity-100"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </li>
                  );
                })}
              </ul>
            )}
          </div>

          {/* Uploaded Documents */}
          <div>
            <div className="mb-2 flex items-center justify-between px-2">
              <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                Uploaded Rulebooks
              </span>
              <span className="text-[11px] text-slate-500">{documents.length}</span>
            </div>

            {documents.length === 0 ? (
              <div className="rounded-lg border border-dashed border-slate-700 p-3 text-xs text-slate-400">
                No public rulebooks uploaded yet. Use Admin Portal to upload policies.
              </div>
            ) : (
              <ul className="space-y-1.5">
                {documents.map((doc) => (
                  <li
                    key={doc.id}
                    className="rounded-lg border border-slate-800 bg-slate-800/40 px-2.5 py-2 text-xs"
                  >
                    <div className="flex items-start gap-2">
                      <FileText className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-400" />
                      <div className="min-w-0 flex-1">
                        <p className="truncate font-medium text-slate-200" title={doc.filename}>
                          {doc.filename}
                        </p>
                        <div className="mt-1 flex flex-wrap items-center gap-1.5 text-[10px] text-slate-400">
                          <span className="rounded bg-slate-700 px-1.5 py-0.5 font-mono uppercase text-slate-200">
                            {doc.file_type}
                          </span>
                          <span>{doc.page_count}p</span>
                          <span>•</span>
                          <span>{doc.chunk_count} chunks</span>
                          {doc.is_sample && (
                            <span className="rounded bg-amber-500/20 px-1.5 py-0.5 text-amber-300">
                              Sample
                            </span>
                          )}
                        </div>
                      </div>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>

        {/* Footer Actions */}
        <div className="border-t border-slate-800 p-3 space-y-1.5">
          <button
            type="button"
            onClick={() => {
              onOpenAdmin();
              onClose();
            }}
            className="flex w-full items-center justify-between rounded-lg px-2.5 py-2 text-xs font-medium text-slate-200 transition hover:bg-slate-800"
          >
            <span className="flex items-center gap-2">
              <ShieldCheck className="h-4 w-4 text-indigo-400" />
              <span>Admin Dashboard</span>
            </span>
            {adminAuth ? (
              <span className="inline-flex items-center gap-1 rounded-full bg-emerald-500/20 px-2 py-0.5 text-[10px] font-semibold text-emerald-300">
                Signed in
              </span>
            ) : (
              <span className="text-[10px] text-slate-400">Sign in</span>
            )}
          </button>

          <button
            type="button"
            onClick={() => {
              onGoHome();
              onClose();
            }}
            className="flex w-full items-center gap-2 rounded-lg px-2.5 py-2 text-xs font-medium text-slate-400 transition hover:bg-slate-800 hover:text-white"
          >
            <Home className="h-4 w-4" />
            <span>Back to Landing Page</span>
          </button>
        </div>
      </aside>
    </>
  );
}
