import React, { useState } from 'react';
import { Bot, ChevronDown, ChevronUp, ExternalLink, Send, Sparkles, UserCheck } from 'lucide-react';

export default function ChatInterface({
  messages = [],
  suggestedQuestions = [],
  onSendMessage,
  loading = false,
  ragStatus = null,
}) {
  const [input, setInput] = useState('');
  const [expandedCitations, setExpandedCitations] = useState({});

  const toggleCitations = (idx) => {
    setExpandedCitations((prev) => ({ ...prev, [idx]: prev[idx] === false }));
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!input.trim() || loading) return;
    onSendMessage(input.trim());
    setInput('');
  };

  return (
    <div className="flex flex-col h-[580px] card-medical overflow-hidden">
      {/* Header */}
      <div className="px-5 py-3.5 bg-gradient-to-r from-obsidian-900 via-obsidian-800 to-obsidian-900 text-white border-b border-wisteria-400/20 flex items-center justify-between gap-2">
        <div className="flex items-center gap-2.5">
          <div className="p-2 rounded-lg bg-iris-500/25 border border-iris-400/40 text-jade-400">
            <Bot className="w-4 h-4" />
          </div>
          <div>
            <h3 className="text-sm font-semibold">Clinical Information Assistant (RAG)</h3>
            <p className="text-[11px] text-wisteria-200/80">
              {ragStatus?.rag_backend || 'ChromaDB Semantic Retrieval • De-identified Context'}
            </p>
          </div>
        </div>
        <span
          className={`px-2.5 py-1 rounded-full text-[11px] font-semibold border shrink-0 ${
            ragStatus?.llm_connected
              ? 'bg-jade-500/20 text-jade-300 border-jade-400/40'
              : 'bg-champagne-500/20 text-champagne-300 border-champagne-400/40'
          }`}
        >
          {ragStatus?.llm_connected ? 'Live Gemini RAG' : 'ChromaDB Retrieval Mode'}
        </span>
      </div>

      {/* Suggested Questions Bar */}
      <div className="px-4 py-2.5 bg-slate-50 dark:bg-obsidian-900/70 border-b border-slate-200 dark:border-wisteria-400/15 flex flex-wrap gap-2">
        <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-slate-500 dark:text-wisteria-300 mr-1">
          <Sparkles className="w-3.5 h-3.5 text-iris-500 dark:text-jade-400" /> Suggested:
        </span>
        {suggestedQuestions.map((q) => (
          <button
            key={q}
            type="button"
            disabled={loading}
            onClick={() => onSendMessage(q)}
            className="text-xs px-2.5 py-1 rounded-full bg-white dark:bg-obsidian-800 hover:bg-iris-500/10 text-slate-700 dark:text-slate-200 hover:text-iris-700 dark:hover:text-wisteria-200 border border-slate-200 dark:border-wisteria-400/25 transition-colors"
          >
            {q}
          </button>
        ))}
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-5 space-y-4 bg-white/60 dark:bg-obsidian-900/40">
        {messages.map((msg, idx) => {
          const isOpen = expandedCitations[idx] !== false;
          return (
            <div
              key={idx}
              className={`flex gap-3 ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
            >
              {msg.role !== 'user' && (
                <div className="w-8 h-8 rounded-xl bg-jade-500/15 border border-jade-400/35 text-jade-600 dark:text-jade-400 flex items-center justify-center shrink-0">
                  <Bot className="w-4 h-4" />
                </div>
              )}
              <div
                className={`max-w-[84%] rounded-2xl px-4 py-3 text-sm leading-relaxed whitespace-pre-line ${
                  msg.role === 'user'
                    ? 'bg-gradient-to-r from-iris-500 to-iris-600 text-white shadow-md'
                    : 'bg-slate-50 dark:bg-obsidian-800/95 border border-slate-200 dark:border-wisteria-400/20 text-slate-800 dark:text-slate-100'
                }`}
              >
                {msg.content}
                {msg.citations && msg.citations.length > 0 && (
                  <div className="mt-3 pt-2.5 border-t border-slate-200 dark:border-wisteria-400/20">
                    <button
                      type="button"
                      onClick={() => toggleCitations(idx)}
                      className="flex items-center justify-between w-full text-[11px] font-bold uppercase tracking-wider text-jade-700 dark:text-jade-400"
                    >
                      <span>Evidence Citations ({msg.citations.length})</span>
                      {isOpen ? (
                        <ChevronUp className="w-3.5 h-3.5" />
                      ) : (
                        <ChevronDown className="w-3.5 h-3.5" />
                      )}
                    </button>
                    {isOpen && (
                      <div className="mt-2 space-y-1.5">
                        {msg.citations.map((c) => (
                          <div
                            key={c.id}
                            className="p-2 rounded-lg bg-white/80 dark:bg-obsidian-900/70 border border-slate-200/80 dark:border-wisteria-400/15 text-xs text-slate-600 dark:text-slate-300"
                          >
                            <div className="flex items-center justify-between gap-2">
                              <span className="font-mono font-semibold text-iris-600 dark:text-wisteria-300">
                                [{c.id}]
                              </span>
                              {c.url && (
                                <a
                                  href={c.url}
                                  target="_blank"
                                  rel="noreferrer"
                                  className="inline-flex items-center gap-1 text-[11px] text-jade-600 dark:text-jade-400 hover:underline"
                                >
                                  Source <ExternalLink className="w-3 h-3" />
                                </a>
                              )}
                            </div>
                            <p className="font-medium text-slate-800 dark:text-white mt-0.5">
                              {c.title} ({c.source})
                            </p>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )}
              </div>
              {msg.role === 'user' && (
                <div className="w-8 h-8 rounded-xl bg-iris-500/20 border border-iris-400/35 text-iris-600 dark:text-wisteria-200 flex items-center justify-center shrink-0">
                  <UserCheck className="w-4 h-4" />
                </div>
              )}
            </div>
          );
        })}
        {loading && (
          <div className="text-xs text-wisteria-300 italic">
            Retrieving ChromaDB evidence &amp; synthesizing grounded explanation...
          </div>
        )}
      </div>

      {/* Input */}
      <form
        onSubmit={handleSubmit}
        className="p-3 bg-slate-50 dark:bg-obsidian-900/80 border-t border-slate-200 dark:border-wisteria-400/15 flex gap-2"
      >
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about inheritance risk, missing testing, or carrier status..."
          className="flex-1 px-4 py-2.5 text-sm bg-white dark:bg-obsidian-800 border border-slate-200 dark:border-wisteria-400/25 rounded-xl focus:outline-none focus:ring-2 focus:ring-iris-500/40"
        />
        <button
          type="submit"
          disabled={loading || !input.trim()}
          className="px-4 py-2.5 rounded-xl bg-gradient-to-r from-iris-500 to-iris-600 hover:from-iris-400 hover:to-iris-500 disabled:opacity-50 text-white text-sm font-medium inline-flex items-center gap-2 transition-all"
        >
          <Send className="w-4 h-4" />
          <span>Send</span>
        </button>
      </form>
    </div>
  );
}
