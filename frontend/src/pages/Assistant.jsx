import React, { useEffect, useState } from 'react';
import { BookOpen, Info } from 'lucide-react';
import ChatInterface from '../components/ChatInterface';
import { assistantAPI, patientsAPI } from '../services/api';

const SUGGESTED_QUESTIONS = [
  'Explain the possible inheritance risk.',
  'What information is missing?',
  'What genetic screening options may be relevant?',
  'Explain the difference between carrier and affected status.',
];

export default function Assistant() {
  const [patients, setPatients] = useState([]);
  const [selectedPatientId, setSelectedPatientId] = useState('');
  const [references, setReferences] = useState([]);
  const [ragStatus, setRagStatus] = useState(null);
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      content:
        'Welcome to the GenHealth Clinical RAG Assistant.\n\nSelect a patient and ask a question. ChromaDB semantic retrieval is active across 90 verified MedlinePlus Genetics medical chunks with de-identified clinical context (no PII is transmitted to external AI).',
      citations: [],
    },
  ]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    Promise.all([patientsAPI.list(), assistantAPI.getReferences()]).then(([pRes, rRes]) => {
      const list = pRes.data || [];
      setPatients(list);
      if (list.length > 0) setSelectedPatientId(String(list[0].id));
      setReferences(rRes.data?.references || []);
    });
  }, []);

  const handleSend = async (question) => {
    setMessages((prev) => [...prev, { role: 'user', content: question }]);
    setLoading(true);
    try {
      const res = await assistantAPI.query({
        patient_id: selectedPatientId ? Number(selectedPatientId) : null,
        question,
      });
      setRagStatus({
        rag_backend: res.data.rag_backend,
        llm_connected: res.data.llm_connected,
      });
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: res.data.answer,
          citations: res.data.citations,
        },
      ]);
    } catch {
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: 'Unable to retrieve assistant response. Please verify the backend API is running.',
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">AI Clinical Assistant</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-0.5">
            Evidence-grounded clinical decision-support Q&amp;A with Live Gemini + ChromaDB RAG
          </p>
        </div>

        <select
          value={selectedPatientId}
          onChange={(e) => setSelectedPatientId(e.target.value)}
          className="px-3.5 py-2 text-sm bg-white dark:bg-obsidian-800 border border-slate-200 dark:border-wisteria-400/25 rounded-xl font-medium"
        >
          <option value="">General Clinical Reference Mode</option>
          {patients.map((p) => (
            <option key={p.id} value={p.id}>
              {p.patient_code} — {p.full_name}
            </option>
          ))}
        </select>
      </div>

      {/* Explicit MVP Honesty Banner */}
      <div className="rounded-2xl bg-iris-500/10 border border-iris-400/30 p-4 flex items-start gap-3 text-xs text-iris-900 dark:text-wisteria-200">
        <Info className="w-4 h-4 text-iris-500 dark:text-jade-400 shrink-0 mt-0.5" />
        <div>
          <strong>ChromaDB Evidence-Grounded RAG Active:</strong> Semantic retrieval runs against
          verified NIH MedlinePlus Genetics medical chunks with de-identified patient context (no
          PII sent externally). If `GEMINI_API_KEY` is configured on the server, live Gemini
          synthesis is enabled; otherwise deterministic evidence synthesis grounds every answer
          with chunk citations without inventing probabilities.
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2">
          <ChatInterface
            messages={messages}
            suggestedQuestions={SUGGESTED_QUESTIONS}
            onSendMessage={handleSend}
            loading={loading}
            ragStatus={ragStatus}
          />
        </div>

        {/* Medical Reference Section */}
        <div className="card-medical p-5 space-y-4 h-fit">
          <div className="flex items-center gap-2 text-slate-900 dark:text-white">
            <BookOpen className="w-4 h-4 text-jade-500 dark:text-jade-400" />
            <h2 className="text-sm font-bold">Verified Medical References</h2>
          </div>
          <div className="space-y-3">
            {references.map((ref) => (
              <div
                key={ref.id}
                className="p-3.5 rounded-xl bg-slate-50 dark:bg-obsidian-900/70 border border-slate-200 dark:border-wisteria-400/15 space-y-1"
              >
                <span className="inline-block px-2 py-0.5 rounded bg-iris-500/15 text-iris-700 dark:text-wisteria-300 font-mono text-[10px] font-bold">
                  {ref.id}
                </span>
                <p className="text-xs font-bold text-slate-900 dark:text-white leading-snug">
                  {ref.title}
                </p>
                <p className="text-[11px] text-slate-500 dark:text-slate-400">
                  {ref.source} • {ref.year}
                </p>
                <p className="text-xs text-slate-600 dark:text-slate-300 leading-relaxed">
                  {ref.summary}
                </p>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
