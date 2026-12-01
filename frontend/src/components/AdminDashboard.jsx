import React, { useCallback, useEffect, useRef, useState } from "react";
import {
  Activity,
  AlertCircle,
  AlertTriangle,
  ArrowLeft,
  BarChart3,
  CheckCircle2,
  Database,
  Eye,
  FileText,
  FileUp,
  Loader2,
  Lock,
  LogOut,
  MessageSquare,
  RefreshCw,
  ShieldCheck,
  Sparkles,
  Trash2,
  X,
} from "lucide-react";
import { api } from "../api/client";

function formatBytes(bytes) {
  if (!bytes) return "0 B";
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function formatDateTime(iso) {
  if (!iso) return "";
  return new Date(iso).toLocaleString([], {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export default function AdminDashboard({
  adminUser,
  onLogout,
  onBackToChat,
  onOpenConversation,
  onDocumentsChanged,
}) {
  const [stats, setStats] = useState(null);
  const [documents, setDocuments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [banner, setBanner] = useState("");

  // Upload state
  const [selectedFile, setSelectedFile] = useState(null);
  const [accessLevel, setAccessLevel] = useState("public");
  const [uploading, setUploading] = useState(false);
  const [dragActive, setDragActive] = useState(false);
  const fileInputRef = useRef(null);

  // Inspect chunks modal
  const [inspectDoc, setInspectDoc] = useState(null);
  const [inspectLoading, setInspectLoading] = useState(false);

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [statsRes, docsRes] = await Promise.all([
        api.getAdminStats(),
        api.listDocuments(true),
      ]);
      setStats(statsRes);
      setDocuments(docsRes);
    } catch (err) {
      if (err.status === 401) {
        onLogout();
        return;
      }
      setError(err.message || "Failed to load administrator dashboard.");
    } finally {
      setLoading(false);
    }
  }, [onLogout]);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  const handleUpload = async (e) => {
    e.preventDefault();
    if (!selectedFile) return;
    setUploading(true);
    setError("");
    setBanner("");
    try {
      const res = await api.uploadDocument(selectedFile, accessLevel);
      setBanner(res.message);
      setSelectedFile(null);
      if (fileInputRef.current) fileInputRef.current.value = "";
      await loadDashboard();
      onDocumentsChanged?.();
    } catch (err) {
      setError(err.message || "Document upload failed.");
    } finally {
      setUploading(false);
    }
  };

  const handleDeleteDoc = async (doc) => {
    if (!window.confirm(`Delete "${doc.filename}" and purge all ${doc.chunk_count} vector chunks?`)) {
      return;
    }
    setError("");
    setBanner("");
    try {
      const res = await api.deleteDocument(doc.id);
      setBanner(res.message);
      await loadDashboard();
      onDocumentsChanged?.();
    } catch (err) {
      setError(err.message || "Failed to delete document.");
    }
  };

  const handleRestoreSample = async () => {
    setError("");
    setBanner("");
    try {
      const res = await api.seedSampleRulebooks();
      setBanner(res.message);
      await loadDashboard();
      onDocumentsChanged?.();
    } catch (err) {
      setError(err.message || "Failed to load sample rulebook.");
    }
  };

  const handleInspect = async (docId) => {
    setInspectLoading(true);
    try {
      const detail = await api.getDocumentDetail(docId);
      setInspectDoc(detail);
    } catch (err) {
      setError(err.message || "Could not load document chunks.");
    } finally {
      setInspectLoading(false);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setDragActive(false);
    const file = e.dataTransfer?.files?.[0];
    if (file) setSelectedFile(file);
  };

  const kb = stats?.knowledge_base;
  const maxTopicCount = Math.max(...(stats?.top_topics?.map((t) => t.count) || [1]), 1);
  const groundedRate =
    stats && stats.total_questions_asked > 0
      ? Math.round((stats.answered_questions / stats.total_questions_asked) * 100)
      : 100;

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      {/* Header */}
      <header className="sticky top-0 z-20 border-b border-slate-200 bg-white px-4 py-3.5 shadow-2xs sm:px-6">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={onBackToChat}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
            >
              <ArrowLeft className="h-3.5 w-3.5" />
              <span>Back to Chat</span>
            </button>
            <div>
              <h1 className="flex items-center gap-2 text-base font-bold text-slate-900 sm:text-lg">
                <ShieldCheck className="h-5 w-5 text-indigo-600" />
                <span>Admin Governance Dashboard</span>
              </h1>
              <p className="text-xs text-slate-500">
                Signed in as <span className="font-semibold text-slate-700">{adminUser}</span>
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={loadDashboard}
              disabled={loading}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
              <span>Refresh</span>
            </button>
            <button
              type="button"
              onClick={onLogout}
              className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-medium text-white hover:bg-slate-800"
            >
              <LogOut className="h-3.5 w-3.5" />
              <span>Sign Out</span>
            </button>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl space-y-6 px-4 py-6 sm:px-6">
        {/* Notifications */}
        {error && (
          <div className="flex items-start justify-between gap-2 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
            <div className="flex items-center gap-2">
              <AlertCircle className="h-4 w-4 shrink-0" />
              <span>{error}</span>
            </div>
            <button type="button" onClick={() => setError("")}>
              <X className="h-4 w-4" />
            </button>
          </div>
        )}

        {banner && (
          <div className="flex items-start justify-between gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">
            <div className="flex items-center gap-2">
              <CheckCircle2 className="h-4 w-4 shrink-0" />
              <span>{banner}</span>
            </div>
            <button type="button" onClick={() => setBanner("")}>
              <X className="h-4 w-4" />
            </button>
          </div>
        )}

        {loading && !stats ? (
          <div className="flex items-center justify-center py-20 text-slate-500">
            <Loader2 className="mr-2 h-5 w-5 animate-spin text-indigo-600" />
            <span>Loading knowledge base telemetry...</span>
          </div>
        ) : (
          <>
            {/* KPI Cards */}
            <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-2xs">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                    Uploaded Documents
                  </span>
                  <FileText className="h-4 w-4 text-indigo-600" />
                </div>
                <p className="mt-2 text-3xl font-bold text-slate-900">
                  {stats?.total_documents ?? 0}
                </p>
                <p className="mt-1 text-xs text-slate-500">
                  {stats?.public_documents ?? 0} public • {stats?.confidential_documents ?? 0} confidential
                </p>
              </div>

              <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-2xs">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                    Questions Asked
                  </span>
                  <MessageSquare className="h-4 w-4 text-emerald-600" />
                </div>
                <p className="mt-2 text-3xl font-bold text-slate-900">
                  {stats?.total_questions_asked ?? 0}
                </p>
                <p className="mt-1 text-xs text-slate-500">
                  {stats?.answered_questions ?? 0} grounded • {stats?.not_found_questions ?? 0} not found
                </p>
              </div>

              <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-2xs">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                    Indexed Vector Chunks
                  </span>
                  <Database className="h-4 w-4 text-violet-600" />
                </div>
                <p className="mt-2 text-3xl font-bold text-slate-900">
                  {stats?.total_chunks ?? 0}
                </p>
                <p className="mt-1 text-xs text-slate-500">
                  Across {stats?.total_conversations ?? 0} conversation session(s)
                </p>
              </div>

              <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-2xs">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                    Answer Grounding &amp; Speed
                  </span>
                  <Activity className="h-4 w-4 text-amber-600" />
                </div>
                <p className="mt-2 text-3xl font-bold text-slate-900">{groundedRate}%</p>
                <p className="mt-1 text-xs text-slate-500">
                  Avg {stats?.average_latency_ms ?? 0} ms • {stats?.contradiction_alerts ?? 0} conflict alerts
                </p>
              </div>
            </section>

            {/* Upload + Knowledge Base Status */}
            <section className="grid gap-6 lg:grid-cols-12">
              {/* Document Upload Card */}
              <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-2xs lg:col-span-7">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h2 className="text-base font-bold text-slate-900">
                      Upload New Rulebook Document
                    </h2>
                    <p className="text-xs text-slate-500">
                      Supports PDF, DOCX, and TXT files (max 10 MB). Knowledge base updates immediately.
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={handleRestoreSample}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-indigo-200 bg-indigo-50 px-3 py-1.5 text-xs font-semibold text-indigo-700 hover:bg-indigo-100"
                  >
                    <Sparkles className="h-3.5 w-3.5" />
                    <span>Restore Sample Rulebook</span>
                  </button>
                </div>

                <form onSubmit={handleUpload} className="mt-4 space-y-4">
                  <div
                    onDragOver={(e) => {
                      e.preventDefault();
                      setDragActive(true);
                    }}
                    onDragLeave={() => setDragActive(false)}
                    onDrop={handleDrop}
                    className={`flex flex-col items-center justify-center rounded-xl border-2 border-dashed p-6 text-center transition ${
                      dragActive
                        ? "border-indigo-500 bg-indigo-50/70"
                        : "border-slate-300 bg-slate-50/70 hover:border-indigo-400"
                    }`}
                  >
                    <FileUp className="h-8 w-8 text-indigo-500" />
                    <p className="mt-2 text-sm font-medium text-slate-700">
                      {selectedFile
                        ? `Selected: ${selectedFile.name} (${formatBytes(selectedFile.size)})`
                        : "Drag and drop a rulebook file here, or click to browse"}
                    </p>
                    <p className="mt-1 text-xs text-slate-400">
                      Accepted formats: .pdf, .docx, .txt
                    </p>
                    <input
                      ref={fileInputRef}
                      type="file"
                      accept=".pdf,.docx,.txt"
                      onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
                      className="mt-3 text-xs text-slate-600 file:mr-3 file:rounded-lg file:border-0 file:bg-indigo-600 file:px-3 file:py-1.5 file:text-xs file:font-semibold file:text-white hover:file:bg-indigo-700"
                    />
                  </div>

                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div className="flex items-center gap-3">
                      <label className="text-xs font-semibold text-slate-600">
                        Access Level:
                      </label>
                      <select
                        value={accessLevel}
                        onChange={(e) => setAccessLevel(e.target.value)}
                        className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-800 focus:border-indigo-500 focus:outline-none"
                      >
                        <option value="public">Public (All Employees)</option>
                        <option value="confidential">Confidential (Admin-Only Restricted)</option>
                      </select>
                    </div>

                    <button
                      type="submit"
                      disabled={!selectedFile || uploading}
                      className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-indigo-700 disabled:cursor-not-allowed disabled:bg-slate-300"
                    >
                      {uploading && <Loader2 className="h-4 w-4 animate-spin" />}
                      <span>{uploading ? "Extracting & Indexing..." : "Upload & Index"}</span>
                    </button>
                  </div>
                </form>
              </div>

              {/* Knowledge Base Status Card */}
              <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-2xs lg:col-span-5">
                <div className="flex items-center justify-between">
                  <h2 className="text-base font-bold text-slate-900">
                    Knowledge Base Status
                  </h2>
                  <span
                    className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                      kb?.status === "healthy"
                        ? "bg-emerald-50 text-emerald-700 border border-emerald-200"
                        : "bg-amber-50 text-amber-700 border border-amber-200"
                    }`}
                  >
                    <span
                      className={`h-2 w-2 rounded-full ${
                        kb?.status === "healthy" ? "bg-emerald-500" : "bg-amber-500"
                      }`}
                    />
                    {kb?.status === "healthy" ? "Healthy" : "Empty"}
                  </span>
                </div>

                <dl className="mt-4 space-y-2.5 text-xs">
                  <div className="flex justify-between gap-2 border-b border-slate-100 pb-2">
                    <dt className="text-slate-500">Vector Database</dt>
                    <dd className="font-semibold text-slate-800">{kb?.vector_store_backend}</dd>
                  </div>
                  <div className="flex justify-between gap-2 border-b border-slate-100 pb-2">
                    <dt className="text-slate-500">Collection Name</dt>
                    <dd className="truncate font-mono text-slate-700">{kb?.collection_name}</dd>
                  </div>
                  <div className="flex justify-between gap-2 border-b border-slate-100 pb-2">
                    <dt className="text-slate-500">Embedding Engine</dt>
                    <dd className="font-mono text-slate-800">
                      {kb?.embedding_provider} ({kb?.embedding_model})
                    </dd>
                  </div>
                  <div className="flex justify-between gap-2 border-b border-slate-100 pb-2">
                    <dt className="text-slate-500">Active LLM Mode</dt>
                    <dd className="font-semibold text-indigo-700">{kb?.llm_provider}</dd>
                  </div>
                  <div className="flex justify-between gap-2">
                    <dt className="text-slate-500">External API Key</dt>
                    <dd className="font-semibold text-slate-800">
                      {kb?.llm_api_configured ? "Configured (.env)" : "Not Set (Offline RAG Active)"}
                    </dd>
                  </div>
                </dl>
              </div>
            </section>

            {/* Uploaded Documents Table */}
            <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-2xs">
              <h2 className="text-base font-bold text-slate-900">
                Indexed Rulebook Documents ({documents.length})
              </h2>
              <p className="mt-0.5 text-xs text-slate-500">
                View extracted chunks or remove outdated documents from the vector index.
              </p>

              {documents.length === 0 ? (
                <div className="mt-4 rounded-xl border border-dashed border-slate-200 p-8 text-center text-sm text-slate-500">
                  No documents currently indexed. Upload a PDF/DOCX/TXT rulebook above or click
                  &ldquo;Restore Sample Rulebook&rdquo;.
                </div>
              ) : (
                <div className="mt-4 overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead>
                      <tr className="border-b border-slate-200 text-[11px] uppercase tracking-wider text-slate-500">
                        <th className="pb-3 pr-4">Document</th>
                        <th className="pb-3 pr-4">Format</th>
                        <th className="pb-3 pr-4">Access</th>
                        <th className="pb-3 pr-4">Pages / Chunks</th>
                        <th className="pb-3 pr-4">Size</th>
                        <th className="pb-3 pr-4">Uploaded</th>
                        <th className="pb-3 text-right">Actions</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {documents.map((doc) => (
                        <tr key={doc.id} className="hover:bg-slate-50/80">
                          <td className="py-3 pr-4 font-medium text-slate-900">
                            <div className="flex items-center gap-2">
                              <FileText className="h-4 w-4 shrink-0 text-indigo-500" />
                              <span>{doc.filename}</span>
                              {doc.is_sample && (
                                <span className="rounded bg-amber-100 px-1.5 py-0.5 text-[10px] font-medium text-amber-800">
                                  Sample
                                </span>
                              )}
                            </div>
                          </td>
                          <td className="py-3 pr-4">
                            <span className="rounded bg-slate-100 px-2 py-0.5 font-mono text-[11px] uppercase text-slate-700">
                              {doc.file_type}
                            </span>
                          </td>
                          <td className="py-3 pr-4">
                            {doc.access_level === "confidential" ? (
                              <span className="inline-flex items-center gap-1 rounded-full bg-rose-50 px-2 py-0.5 text-[11px] font-semibold text-rose-700 border border-rose-200">
                                <Lock className="h-3 w-3" />
                                Confidential
                              </span>
                            ) : (
                              <span className="inline-flex items-center rounded-full bg-emerald-50 px-2 py-0.5 text-[11px] font-semibold text-emerald-700 border border-emerald-200">
                                Public
                              </span>
                            )}
                          </td>
                          <td className="py-3 pr-4 font-mono text-slate-600">
                            {doc.page_count}p / {doc.chunk_count} chunks
                          </td>
                          <td className="py-3 pr-4 text-slate-600">
                            {formatBytes(doc.file_size_bytes)}
                          </td>
                          <td className="py-3 pr-4 text-slate-500">
                            {formatDateTime(doc.created_at)}
                          </td>
                          <td className="py-3 text-right">
                            <div className="inline-flex items-center gap-1.5">
                              <button
                                type="button"
                                onClick={() => handleInspect(doc.id)}
                                className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-[11px] font-medium text-slate-700 hover:bg-slate-100"
                              >
                                <Eye className="h-3.5 w-3.5" />
                                <span>Chunks</span>
                              </button>
                              <button
                                type="button"
                                onClick={() => handleDeleteDoc(doc)}
                                className="inline-flex items-center gap-1 rounded-lg border border-rose-200 bg-rose-50 px-2.5 py-1 text-[11px] font-medium text-rose-700 hover:bg-rose-100"
                              >
                                <Trash2 className="h-3.5 w-3.5" />
                                <span>Remove</span>
                              </button>
                            </div>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </section>

            {/* Analytics & Recent Conversations */}
            <section className="grid gap-6 lg:grid-cols-12">
              {/* Usage Statistics */}
              <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-2xs lg:col-span-5">
                <div className="flex items-center gap-2">
                  <BarChart3 className="h-4 w-4 text-indigo-600" />
                  <h2 className="text-base font-bold text-slate-900">
                    Top Queried Policy Topics
                  </h2>
                </div>

                {!stats?.top_topics?.length ? (
                  <p className="mt-4 text-xs text-slate-500">
                    No queries logged yet. Ask questions in the chat to populate analytics.
                  </p>
                ) : (
                  <div className="mt-4 space-y-3">
                    {stats.top_topics.map((item) => {
                      const pct = Math.round((item.count / maxTopicCount) * 100);
                      return (
                        <div key={item.topic}>
                          <div className="mb-1 flex justify-between text-xs">
                            <span className="font-medium text-slate-700">{item.topic}</span>
                            <span className="font-mono text-slate-500">{item.count}</span>
                          </div>
                          <div className="h-2 w-full overflow-hidden rounded-full bg-slate-100">
                            <div
                              className="h-full rounded-full bg-indigo-600"
                              style={{ width: `${pct}%` }}
                            />
                          </div>
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>

              {/* Recent Conversations */}
              <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-2xs lg:col-span-7">
                <h2 className="text-base font-bold text-slate-900">
                  Recent Conversations ({stats?.recent_conversations?.length ?? 0})
                </h2>

                {!stats?.recent_conversations?.length ? (
                  <p className="mt-4 text-xs text-slate-500">
                    No user conversations recorded yet.
                  </p>
                ) : (
                  <div className="mt-4 divide-y divide-slate-100">
                    {stats.recent_conversations.map((conv) => (
                      <div
                        key={conv.id}
                        className="flex items-center justify-between gap-3 py-3 text-xs"
                      >
                        <div className="min-w-0 flex-1">
                          <button
                            type="button"
                            onClick={() => onOpenConversation(conv.id)}
                            className="truncate font-semibold text-indigo-700 hover:underline text-left block max-w-full"
                          >
                            {conv.last_question}
                          </button>
                          <p className="mt-0.5 text-[11px] text-slate-500">
                            {conv.message_count} messages • {formatDateTime(conv.updated_at)}
                          </p>
                        </div>
                        {conv.is_not_found ? (
                          <span className="inline-flex shrink-0 items-center gap-1 rounded-full bg-amber-50 px-2.5 py-0.5 text-[11px] font-medium text-amber-800 border border-amber-200">
                            <AlertTriangle className="h-3 w-3" />
                            Missing Info
                          </span>
                        ) : (
                          <span className="inline-flex shrink-0 items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-0.5 text-[11px] font-medium text-emerald-700 border border-emerald-200">
                            <CheckCircle2 className="h-3 w-3" />
                            Grounded
                          </span>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </section>
          </>
        )}
      </main>

      {/* Chunk Inspector Modal */}
      {(inspectDoc || inspectLoading) && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-4 backdrop-blur-xs">
          <div className="flex max-h-[85vh] w-full max-w-3xl flex-col rounded-2xl border border-slate-200 bg-white shadow-2xl">
            <div className="flex items-center justify-between border-b border-slate-200 px-5 py-4">
              <div>
                <h3 className="text-base font-bold text-slate-900">
                  {inspectDoc?.document.filename || "Loading chunks..."}
                </h3>
                {inspectDoc && (
                  <p className="text-xs text-slate-500">
                    {inspectDoc.chunks.length} indexed chunks • {inspectDoc.document.page_count} page(s)
                  </p>
                )}
              </div>
              <button
                type="button"
                onClick={() => setInspectDoc(null)}
                className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-600"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <div className="flex-1 space-y-3 overflow-y-auto p-5">
              {inspectLoading ? (
                <div className="flex items-center justify-center py-10 text-sm text-slate-500">
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                  Loading extracted chunks...
                </div>
              ) : (
                inspectDoc?.chunks.map((ch) => (
                  <div
                    key={ch.id}
                    className="rounded-xl border border-slate-200 bg-slate-50 p-3.5 text-xs"
                  >
                    <div className="mb-1.5 flex flex-wrap items-center justify-between gap-2">
                      <span className="font-semibold text-indigo-700">
                        Chunk #{ch.chunk_index + 1} • Page {ch.page_number} • {ch.section}
                      </span>
                      <span className="font-mono text-[10px] text-slate-400">
                        {ch.char_count} chars
                      </span>
                    </div>
                    <p className="whitespace-pre-line leading-relaxed text-slate-700">
                      {ch.preview_text}
                    </p>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
