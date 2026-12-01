import React, { useEffect, useRef, useState } from "react";
import {
  AlertCircle,
  BookOpen,
  Eraser,
  Loader2,
  Menu,
  RefreshCw,
  Send,
  ShieldCheck,
  Sparkles,
  X,
} from "lucide-react";
import MessageBubble from "./MessageBubble";

const SUGGESTED_QUESTIONS = [
  "How many leaves can an employee take?",
  "What are the official working hours?",
  "What is the company's work-from-home policy?",
  "What happens if an employee arrives late?",
  "What is the company's dress code?",
  "Compare work from home policy and attendance policy",
  "Summarize the IT and cybersecurity policy",
];

export default function ChatInterface({
  messages,
  conversationTitle,
  isLoading,
  error,
  onDismissError,
  onRetryLast,
  onSendMessage,
  onClearChat,
  onOpenSidebar,
  onOpenAdmin,
  health,
}) {
  const [input, setInput] = useState("");
  const endRef = useRef(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isLoading]);

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!input.trim() || isLoading) return;
    const text = input;
    setInput("");
    onSendMessage(text);
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e);
    }
  };

  return (
    <div className="flex min-w-0 flex-1 flex-col bg-slate-50">
      {/* Top Bar */}
      <header className="flex items-center justify-between gap-3 border-b border-slate-200 bg-white px-4 py-3 shadow-2xs sm:px-6">
        <div className="flex min-w-0 items-center gap-3">
          <button
            type="button"
            onClick={onOpenSidebar}
            className="rounded-lg border border-slate-200 p-2 text-slate-600 hover:bg-slate-100 lg:hidden"
            aria-label="Open sidebar"
          >
            <Menu className="h-4 w-4" />
          </button>

          <div className="min-w-0">
            <h1 className="truncate text-sm font-bold text-slate-900 sm:text-base">
              {conversationTitle || "New Policy Inquiry"}
            </h1>
            <p className="truncate text-[11px] text-slate-500">
              {health
                ? `${health.indexed_chunks} chunks indexed • ${health.llm_provider}`
                : "Grounded exclusively in uploaded rulebook documents"}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          {messages.length > 0 && (
            <button
              type="button"
              onClick={onClearChat}
              disabled={isLoading}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 transition hover:bg-slate-50 disabled:opacity-50"
            >
              <Eraser className="h-3.5 w-3.5 text-slate-500" />
              <span className="hidden sm:inline">Clear Chat</span>
            </button>
          )}
          <button
            type="button"
            onClick={onOpenAdmin}
            className="inline-flex items-center gap-1.5 rounded-lg border border-indigo-200 bg-indigo-50 px-3 py-1.5 text-xs font-semibold text-indigo-700 transition hover:bg-indigo-100"
          >
            <ShieldCheck className="h-3.5 w-3.5" />
            <span className="hidden sm:inline">Admin</span>
          </button>
        </div>
      </header>

      {/* Scrollable Message Area */}
      <div className="flex-1 overflow-y-auto px-4 py-6 sm:px-6">
        <div className="mx-auto max-w-3xl space-y-6">
          {messages.length === 0 ? (
            <div className="py-6 sm:py-10">
              <div className="rounded-2xl border border-slate-200 bg-white p-6 text-center shadow-2xs sm:p-8">
                <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-indigo-50 text-indigo-600">
                  <BookOpen className="h-6 w-6" />
                </div>
                <h2 className="mt-4 text-lg font-bold text-slate-900 sm:text-xl">
                  Ask About Company Policies &amp; Regulations
                </h2>
                <p className="mx-auto mt-2 max-w-lg text-sm text-slate-600">
                  I retrieve answers strictly from the uploaded company rulebooks and provide
                  exact page and section citations. Ask follow-up questions anytime.
                </p>

                <div className="mt-6 text-left">
                  <div className="mb-2.5 flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                    <Sparkles className="h-3.5 w-3.5 text-indigo-500" />
                    <span>Suggested Policy Questions</span>
                  </div>
                  <div className="grid gap-2 sm:grid-cols-2">
                    {SUGGESTED_QUESTIONS.map((q) => (
                      <button
                        key={q}
                        type="button"
                        onClick={() => onSendMessage(q)}
                        className="rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-left text-xs font-medium text-slate-700 transition hover:border-indigo-300 hover:bg-indigo-50 hover:text-indigo-800"
                      >
                        {q}
                      </button>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          ) : (
            messages.map((msg) => <MessageBubble key={msg.id} message={msg} />)
          )}

          {/* Loading Indicator */}
          {isLoading && (
            <div className="flex items-start gap-3">
              <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-slate-900 text-white">
                <Loader2 className="h-4 w-4 animate-spin" />
              </div>
              <div className="rounded-2xl rounded-tl-sm border border-slate-200 bg-white px-4 py-3 text-xs font-medium text-slate-600 shadow-2xs">
                <span className="inline-flex items-center gap-2">
                  <span>Searching rulebook vector index &amp; verifying citations...</span>
                </span>
              </div>
            </div>
          )}

          {/* Error Message Banner */}
          {error && (
            <div className="flex items-start justify-between gap-3 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs text-rose-800">
              <div className="flex items-start gap-2">
                <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
                <div>
                  <p className="font-semibold">Unable to process request</p>
                  <p className="mt-0.5 text-rose-700">{error}</p>
                </div>
              </div>
              <div className="flex items-center gap-2">
                {onRetryLast && (
                  <button
                    type="button"
                    onClick={onRetryLast}
                    className="inline-flex items-center gap-1 rounded-lg border border-rose-300 bg-white px-2.5 py-1 font-semibold text-rose-700 hover:bg-rose-100"
                  >
                    <RefreshCw className="h-3 w-3" />
                    Retry
                  </button>
                )}
                <button
                  type="button"
                  onClick={onDismissError}
                  className="rounded p-1 text-rose-500 hover:bg-rose-100"
                  aria-label="Dismiss error"
                >
                  <X className="h-3.5 w-3.5" />
                </button>
              </div>
            </div>
          )}

          <div ref={endRef} />
        </div>
      </div>

      {/* Bottom Input Composer */}
      <footer className="border-t border-slate-200 bg-white px-4 py-3 sm:px-6">
        <form
          onSubmit={handleSubmit}
          className="mx-auto flex max-w-3xl items-end gap-2.5"
        >
          <div className="relative flex-1">
            <textarea
              rows={1}
              value={input}
              maxLength={2000}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              disabled={isLoading}
              placeholder="Ask a question about company rules, leaves, WFH, timings, dress code..."
              className="max-h-36 min-h-[46px] w-full resize-none rounded-xl border border-slate-300 bg-slate-50 px-4 py-3 pr-14 text-sm text-slate-900 placeholder:text-slate-400 focus:border-indigo-500 focus:bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500/20 disabled:opacity-60"
            />
            {input.length > 1500 && (
              <span className="absolute bottom-2 right-3 text-[10px] text-slate-400">
                {input.length}/2000
              </span>
            )}
          </div>

          <button
            type="submit"
            disabled={!input.trim() || isLoading}
            className="inline-flex h-[46px] shrink-0 items-center justify-center gap-1.5 rounded-xl bg-indigo-600 px-4 text-sm font-semibold text-white shadow-xs transition hover:bg-indigo-700 disabled:cursor-not-allowed disabled:bg-slate-300"
          >
            {isLoading ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Send className="h-4 w-4" />
            )}
            <span className="hidden sm:inline">Send</span>
          </button>
        </form>
        <p className="mx-auto mt-1.5 max-w-3xl text-center text-[11px] text-slate-400">
          Answers are strictly grounded in uploaded rulebooks. Verify official exceptions with HR.
        </p>
      </footer>
    </div>
  );
}
