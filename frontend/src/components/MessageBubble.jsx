import React, { useState } from "react";
import {
  AlertTriangle,
  BookOpen,
  Bot,
  ChevronDown,
  ChevronUp,
  Clock,
  FileCheck2,
  Info,
  User,
} from "lucide-react";

function formatTimestamp(iso) {
  if (!iso) return "";
  return new Date(iso).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

function parseStructuredAnswer(content) {
  const answerMatch = content.match(/Answer:\s*([\s\S]*?)(?=\n\s*Policy Details:|\n\s*Source:|$)/i);
  const detailsMatch = content.match(/Policy Details:\s*([\s\S]*?)(?=\n\s*Source:|$)/i);
  const sourceMatch = content.match(/Source:\s*([\s\S]*)$/i);

  if (!answerMatch && !detailsMatch && !sourceMatch) {
    return null;
  }

  return {
    answer: answerMatch ? answerMatch[1].trim() : "",
    details: detailsMatch ? detailsMatch[1].trim() : "",
    source: sourceMatch ? sourceMatch[1].trim() : "",
  };
}

export default function MessageBubble({ message }) {
  const [expandedCiteIdx, setExpandedCiteIdx] = useState(null);
  const isUser = message.role === "user";

  if (isUser) {
    return (
      <div className="flex justify-end">
        <div className="flex max-w-[85%] items-start gap-2.5 sm:max-w-[75%]">
          <div className="rounded-2xl rounded-tr-xs bg-indigo-600 px-4 py-3 text-sm leading-relaxed text-white shadow-xs">
            <p className="whitespace-pre-wrap">{message.content}</p>
            <div className="mt-1.5 flex items-center justify-end gap-1 text-[10px] text-indigo-200">
              <Clock className="h-3 w-3" />
              <span>{formatTimestamp(message.created_at)}</span>
            </div>
          </div>
          <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-indigo-100 text-indigo-700">
            <User className="h-4 w-4" />
          </div>
        </div>
      </div>
    );
  }

  const parsed = parseStructuredAnswer(message.content);
  const citations = message.citations || [];

  return (
    <div className="flex justify-start">
      <div className="flex max-w-[95%] items-start gap-2.5 sm:max-w-[85%]">
        <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-slate-900 text-white shadow-xs">
          <Bot className="h-4 w-4" />
        </div>

        <div className="min-w-0 flex-1 rounded-2xl rounded-tl-xs border border-slate-200 bg-white p-4 shadow-xs">
          {/* Warning Banners */}
          {message.has_contradiction && (
            <div className="mb-3 flex items-start gap-2 rounded-xl border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-900">
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
              <div>
                <span className="font-semibold">Policy Contradiction Detected:</span>{" "}
                Multiple uploaded documents contain conflicting details on this topic. Review both cited sources below.
              </div>
            </div>
          )}

          {message.is_not_found && (
            <div className="mb-2 flex items-start gap-2 rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5 text-sm text-slate-700">
              <Info className="mt-0.5 h-4 w-4 shrink-0 text-slate-500" />
              <p className="leading-relaxed">{message.content}</p>
            </div>
          )}

          {/* Structured Answer Layout */}
          {!message.is_not_found && parsed ? (
            <div className="space-y-3 text-sm leading-relaxed text-slate-800">
              {parsed.answer && (
                <div>
                  <span className="mb-1 inline-block rounded bg-indigo-50 px-2 py-0.5 text-[11px] font-semibold uppercase tracking-wide text-indigo-700">
                    Answer
                  </span>
                  <p className="whitespace-pre-line font-medium text-slate-900">
                    {parsed.answer}
                  </p>
                </div>
              )}

              {parsed.details && (
                <div className="rounded-xl border border-slate-100 bg-slate-50/80 p-3">
                  <span className="mb-1 inline-block text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                    Policy Details
                  </span>
                  <p className="whitespace-pre-line text-[13px] leading-relaxed text-slate-700">
                    {parsed.details}
                  </p>
                </div>
              )}

              {parsed.source && citations.length === 0 && (
                <div className="text-xs text-slate-600">
                  <span className="font-semibold text-slate-700">Source: </span>
                  <span className="whitespace-pre-line">{parsed.source}</span>
                </div>
              )}
            </div>
          ) : (
            !message.is_not_found && (
              <p className="whitespace-pre-wrap text-sm leading-relaxed text-slate-800">
                {message.content}
              </p>
            )
          )}

          {/* Interactive Source Citations */}
          {citations.length > 0 && (
            <div className="mt-3.5 border-t border-slate-100 pt-3">
              <div className="mb-2 flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wide text-emerald-700">
                <FileCheck2 className="h-3.5 w-3.5" />
                <span>Verified Rulebook Sources ({citations.length})</span>
              </div>

              <div className="space-y-1.5">
                {citations.map((cite, idx) => {
                  const isExpanded = expandedCiteIdx === idx;
                  const pct = Math.round((cite.relevance_score || 0) * 100);
                  return (
                    <div
                      key={`${cite.document_id}-${cite.page_number}-${idx}`}
                      className="rounded-lg border border-emerald-200/80 bg-emerald-50/40 text-xs"
                    >
                      <button
                        type="button"
                        onClick={() => setExpandedCiteIdx(isExpanded ? null : idx)}
                        className="flex w-full items-center justify-between gap-2 px-3 py-2 text-left transition hover:bg-emerald-50"
                      >
                        <div className="flex min-w-0 items-center gap-2">
                          <BookOpen className="h-3.5 w-3.5 shrink-0 text-emerald-700" />
                          <span className="truncate font-semibold text-slate-800">
                            {cite.document_name}
                          </span>
                          <span className="shrink-0 rounded bg-white px-1.5 py-0.5 font-mono text-[10px] font-medium text-emerald-800 border border-emerald-200">
                            Page {cite.page_number}
                          </span>
                          <span className="hidden truncate text-slate-600 sm:inline">
                            • {cite.section}
                          </span>
                        </div>
                        <div className="flex shrink-0 items-center gap-2 text-slate-500">
                          <span className="font-mono text-[10px]">{pct}% match</span>
                          {isExpanded ? (
                            <ChevronUp className="h-3.5 w-3.5" />
                          ) : (
                            <ChevronDown className="h-3.5 w-3.5" />
                          )}
                        </div>
                      </button>

                      {isExpanded && (
                        <div className="border-t border-emerald-200/60 bg-white/80 px-3 py-2 text-[12px] leading-relaxed text-slate-600">
                          <p className="mb-1 font-semibold text-slate-700 sm:hidden">
                            Section: {cite.section}
                          </p>
                          <p className="italic">&ldquo;{cite.excerpt}&rdquo;</p>
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          {/* Timestamp & Provider Footer */}
          <div className="mt-3 flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-400">
            <span className="inline-flex items-center gap-1">
              <Clock className="h-3 w-3" />
              <span>{formatTimestamp(message.created_at)}</span>
            </span>
            <div className="flex items-center gap-2 font-mono text-[10px]">
              {message.provider_used && <span>{message.provider_used}</span>}
              {message.latency_ms > 0 && <span>• {message.latency_ms} ms</span>}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
