import React from "react";
import {
  ArrowRight,
  BookOpen,
  CheckCircle2,
  FileSearch,
  Layers,
  MessageSquare,
  Scale,
  ShieldCheck,
  Sparkles,
} from "lucide-react";

const SAMPLE_QUESTIONS = [
  "How many leaves can an employee take?",
  "What are the official working hours?",
  "What is the company's work-from-home policy?",
  "What happens if an employee arrives late?",
  "What is the company's dress code?",
];

const FEATURES = [
  {
    icon: FileSearch,
    title: "Strictly Grounded RAG",
    description:
      "Answers only from uploaded PDF, DOCX, and TXT company rulebooks. If a policy is absent, it states so clearly instead of guessing.",
  },
  {
    icon: BookOpen,
    title: "Exact Page & Section Citations",
    description:
      "Every response includes structured Answer, Policy Details, and Source blocks with document name, page number, section, and excerpt.",
  },
  {
    icon: Scale,
    title: "Policy Comparison & Conflict Alerts",
    description:
      "Compare two policies side-by-side, summarize long sections, follow multi-turn context, and detect contradictory rules across documents.",
  },
  {
    icon: ShieldCheck,
    title: "Admin Governance & Security",
    description:
      "JWT-authenticated admin dashboard, magic-byte file validation, confidential document isolation, and prompt-injection defense.",
  },
];

export default function LandingPage({
  onStartChat,
  onAskSuggested,
  onOpenAdmin,
  health,
  publicDocuments,
}) {
  return (
    <div className="min-h-screen bg-gradient-to-b from-slate-50 via-white to-indigo-50/40 text-slate-900">
      {/* Top Navbar */}
      <header className="sticky top-0 z-20 border-b border-slate-200/80 bg-white/85 backdrop-blur-md">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3.5 sm:px-6">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-600 text-white shadow-sm">
              <BookOpen className="h-5 w-5" />
            </div>
            <div>
              <span className="text-base font-bold tracking-tight text-slate-900">
                RuleBook AI
              </span>
              <span className="ml-2 hidden rounded-full bg-indigo-50 px-2.5 py-0.5 text-xs font-medium text-indigo-700 sm:inline-block">
                GenAI RAG Project
              </span>
            </div>
          </div>

          <div className="flex items-center gap-2.5">
            <button
              type="button"
              onClick={onOpenAdmin}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm font-medium text-slate-700 transition hover:bg-slate-50 hover:text-slate-900"
            >
              <ShieldCheck className="h-4 w-4 text-indigo-600" />
              <span>Admin Portal</span>
            </button>
            <button
              type="button"
              onClick={onStartChat}
              className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white shadow-sm transition hover:bg-indigo-700"
            >
              <span>Start Chat</span>
              <ArrowRight className="h-4 w-4" />
            </button>
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <main className="mx-auto max-w-6xl px-4 pb-20 pt-12 sm:px-6 lg:pt-16">
        <div className="mx-auto max-w-3xl text-center">
          <div className="mb-5 inline-flex items-center gap-2 rounded-full border border-indigo-200 bg-indigo-50/80 px-3.5 py-1 text-xs font-medium text-indigo-800">
            <Sparkles className="h-3.5 w-3.5 text-indigo-600" />
            <span>
              Retrieval-Augmented Generation • ChromaDB Vector Search • Grounded Citations
            </span>
          </div>

          <h1 className="text-3xl font-bold tracking-tight text-slate-900 sm:text-5xl sm:leading-tight">
            Company Rulebook &amp;{" "}
            <span className="text-indigo-600">HR Policy Assistant</span>
          </h1>

          <p className="mt-5 text-base leading-relaxed text-slate-600 sm:text-lg">
            Ask natural language questions about leave entitlements, official working hours,
            hybrid work-from-home rules, attendance penalties, IT security, dress code, and
            reimbursements. Every answer is retrieved directly from uploaded company
            documents with verifiable page and section citations.
          </p>

          <div className="mt-8 flex flex-wrap items-center justify-center gap-3">
            <button
              type="button"
              onClick={onStartChat}
              className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-6 py-3.5 text-base font-semibold text-white shadow-md shadow-indigo-600/20 transition hover:bg-indigo-700"
            >
              <MessageSquare className="h-5 w-5" />
              <span>Start Chat</span>
              <ArrowRight className="h-4 w-4" />
            </button>
            <button
              type="button"
              onClick={onOpenAdmin}
              className="inline-flex items-center gap-2 rounded-xl border border-slate-300 bg-white px-5 py-3.5 text-base font-medium text-slate-700 shadow-xs transition hover:border-slate-400 hover:bg-slate-50"
            >
              <Layers className="h-5 w-5 text-slate-500" />
              <span>Manage Rulebooks (Admin)</span>
            </button>
          </div>

          {/* Live System Status Strip */}
          <div className="mt-7 flex flex-wrap items-center justify-center gap-x-6 gap-y-2 text-xs text-slate-500">
            <span className="inline-flex items-center gap-1.5">
              <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" />
              <span>
                {publicDocuments.length} Public Rulebook{publicDocuments.length === 1 ? "" : "s"} Indexed
              </span>
            </span>
            <span className="inline-flex items-center gap-1.5">
              <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" />
              <span>{health?.indexed_chunks ?? 0} Vector Chunks Ready</span>
            </span>
            <span className="inline-flex items-center gap-1.5">
              <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" />
              <span>Engine: {health?.llm_provider || "Connecting..."}</span>
            </span>
          </div>
        </div>

        {/* Interactive Quick Questions */}
        <section className="mx-auto mt-12 max-w-4xl rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="flex flex-col justify-between gap-2 sm:flex-row sm:items-center">
            <div>
              <h2 className="text-sm font-semibold uppercase tracking-wider text-indigo-600">
                Try Suggested Policy Questions
              </h2>
              <p className="mt-0.5 text-sm text-slate-500">
                Click any question below to launch the chat workspace with an instant grounded lookup.
              </p>
            </div>
            <span className="inline-flex w-fit items-center rounded-md bg-amber-50 px-2.5 py-1 text-xs font-medium text-amber-800 border border-amber-200">
              Fictional Demo Data: NovaPeak Technologies
            </span>
          </div>

          <div className="mt-4 flex flex-wrap gap-2.5">
            {SAMPLE_QUESTIONS.map((q) => (
              <button
                key={q}
                type="button"
                onClick={() => onAskSuggested(q)}
                className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2 text-left text-sm font-medium text-slate-700 transition hover:border-indigo-300 hover:bg-indigo-50 hover:text-indigo-800"
              >
                <MessageSquare className="h-3.5 w-3.5 shrink-0 text-indigo-500" />
                <span>{q}</span>
              </button>
            ))}
          </div>
        </section>

        {/* Feature Cards */}
        <section className="mt-12 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {FEATURES.map((feat) => {
            const Icon = feat.icon;
            return (
              <div
                key={feat.title}
                className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs transition hover:border-indigo-200 hover:shadow-md"
              >
                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-indigo-50 text-indigo-600">
                  <Icon className="h-5 w-5" />
                </div>
                <h3 className="mt-4 text-base font-semibold text-slate-900">
                  {feat.title}
                </h3>
                <p className="mt-2 text-sm leading-relaxed text-slate-600">
                  {feat.description}
                </p>
              </div>
            );
          })}
        </section>

        {/* Academic Disclaimer Footer */}
        <footer className="mt-14 rounded-xl border border-slate-200 bg-slate-100/70 px-4 py-3.5 text-center text-xs text-slate-500">
          Academic GenAI Project Demonstration — Preloaded policies for{" "}
          <strong className="font-semibold text-slate-700">
            NovaPeak Technologies Pvt. Ltd.
          </strong>{" "}
          are 100% fictional demonstration content and do not constitute legal or real HR advice.
        </footer>
      </main>
    </div>
  );
}
