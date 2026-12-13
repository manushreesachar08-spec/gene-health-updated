import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Bot,
  CheckCircle2,
  Dna,
  FileDown,
  FileUp,
  GitFork,
  LogOut,
  ShieldCheck,
  UserCheck,
} from 'lucide-react';
import FamilyTree from '../components/FamilyTree';
import StatusBadge from '../components/StatusBadge';
import ChatInterface from '../components/ChatInterface';
import { MolecularBackdrop } from '../components/GenomicVisuals';
import { ThemeToggle } from '../context/ThemeContext';
import { assistantAPI, patientPortalAPI, reportsAPI } from '../services/api';

const TABS = [
  { id: 'overview', label: 'Overview & Results', icon: UserCheck },
  { id: 'profile', label: 'Profile & Partner', icon: Dna },
  { id: 'family', label: 'Family Tree', icon: GitFork },
  { id: 'consent', label: 'Consent & Uploads', icon: ShieldCheck },
  { id: 'assistant', label: 'Clinical Q&A', icon: Bot },
];

export default function PatientPortal() {
  const [tab, setTab] = useState('overview');
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [toast, setToast] = useState('');
  const [ragStatus, setRagStatus] = useState(null);
  const navigate = useNavigate();

  const [profileForm, setProfileForm] = useState({});
  const [familyForm, setFamilyForm] = useState({
    name: '',
    relationship_type: 'Maternal Aunt',
    lineage: 'maternal',
    generation: 2,
    known_condition: 'None reported',
    genetic_status: 'unknown',
    notes: '',
  });
  const [uploadForm, setUploadForm] = useState({
    title: '',
    file_name: 'synthetic_carrier_report.txt',
    file_type: 'txt',
    summary_text: '',
  });
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      content:
        'Welcome to your GenHealth Patient Assistant. Ask about inheritance patterns, carrier status, or pre-conception screening. All responses are grounded in public medical references and require review by your clinician.',
      citations: [],
    },
  ]);
  const [chatLoading, setChatLoading] = useState(false);

  const loadDashboard = async () => {
    setLoading(true);
    try {
      const res = await patientPortalAPI.dashboard();
      setData(res.data);
      const p = res.data.patient;
      setProfileForm({
        age: p.age,
        gender: p.gender,
        contact_phone: p.contact_phone || '',
        partner_name: p.partner_name || '',
        partner_age: p.partner_age || '',
        partner_gender: p.partner_gender || 'Male',
        partner_medical_history: p.partner_medical_history || '',
        carrier_status: p.carrier_status || 'unknown',
        partner_carrier_status: p.partner_carrier_status || 'unknown',
        family_history: p.family_history || '',
      });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDashboard();
  }, []);

  const showToast = (msg) => {
    setToast(msg);
    setTimeout(() => setToast(''), 3500);
  };

  const handleLogout = () => {
    localStorage.removeItem('genebridge_token');
    localStorage.removeItem('genebridge_role');
    localStorage.removeItem('genebridge_patient_account');
    navigate('/login?role=patient');
  };

  const handleSaveProfile = async (e) => {
    e.preventDefault();
    await patientPortalAPI.updateProfile({
      ...profileForm,
      age: Number(profileForm.age),
      partner_age: profileForm.partner_age ? Number(profileForm.partner_age) : null,
    });
    await loadDashboard();
    showToast('Personal & partner genetic profile updated.');
  };

  const handleAddFamily = async (e) => {
    e.preventDefault();
    await patientPortalAPI.addFamilyMember({
      ...familyForm,
      generation: Number(familyForm.generation),
    });
    setFamilyForm({
      name: '',
      relationship_type: 'Maternal Aunt',
      lineage: 'maternal',
      generation: 2,
      known_condition: 'None reported',
      genetic_status: 'unknown',
      notes: '',
    });
    await loadDashboard();
    showToast('Family member added to your 3-generation tree.');
  };

  const handleConsentToggle = async (doctorId, nextStatus) => {
    await patientPortalAPI.updateConsent({ doctor_id: doctorId, status: nextStatus });
    await loadDashboard();
    showToast(`Clinician consent ${nextStatus}.`);
  };

  const handleUpload = async (e) => {
    e.preventDefault();
    await patientPortalAPI.uploadReport(uploadForm);
    setUploadForm({
      title: '',
      file_name: 'synthetic_carrier_report.txt',
      file_type: 'txt',
      summary_text: '',
    });
    await loadDashboard();
    showToast('Synthetic report uploaded and encrypted (AES-256-GCM).');
  };

  const handleDownloadPdf = async () => {
    if (!data?.patient) return;
    const res = await reportsAPI.generatePdf({ patient_id: data.patient.id });
    const blob = new Blob([res.data], { type: 'application/pdf' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `GeneBridge_Assessment_${data.patient.patient_code}.pdf`;
    a.click();
    window.URL.revokeObjectURL(url);
  };

  const handleSendChat = async (question) => {
    setMessages((prev) => [...prev, { role: 'user', content: question }]);
    setChatLoading(true);
    try {
      const res = await assistantAPI.query({
        patient_id: data?.patient?.id,
        question,
      });
      setRagStatus({
        rag_backend: res.data.rag_backend,
        llm_connected: res.data.llm_connected,
      });
      setMessages((prev) => [
        ...prev,
        { role: 'assistant', content: res.data.answer, citations: res.data.citations },
      ]);
    } finally {
      setChatLoading(false);
    }
  };

  if (loading || !data) {
    return (
      <div className="min-h-screen bg-[#F7F6FC] dark:bg-obsidian-900 flex items-center justify-center text-sm text-slate-500 dark:text-wisteria-300">
        Loading Patient Portal...
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[#F7F6FC] dark:bg-obsidian-900 text-slate-900 dark:text-slate-100 relative overflow-hidden transition-colors">
      <MolecularBackdrop />

      <header className="relative z-20 bg-obsidian-900/95 backdrop-blur-xl text-white border-b border-wisteria-400/20 px-6 py-4">
        <div className="max-w-7xl mx-auto flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-iris-500/30 to-jade-500/30 border border-jade-400/40 flex items-center justify-center text-jade-400">
              <Dna className="w-5 h-5" />
            </div>
            <div>
              <h1 className="font-bold text-base">GenHealth — Patient Portal</h1>
              <p className="text-xs text-wisteria-300">
                {data.patient.full_name} (<span className="font-mono">{data.patient.patient_code}</span>) • Synthetic Academic Profile
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <ThemeToggle />
            <button
              onClick={handleDownloadPdf}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-gradient-to-r from-jade-500 to-jade-600 hover:from-jade-400 hover:to-jade-500 text-xs font-semibold text-white"
            >
              <FileDown className="w-4 h-4" /> Download My Report
            </button>
            <button
              onClick={handleLogout}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-white/10 hover:bg-white/20 text-xs font-medium"
            >
              <LogOut className="w-4 h-4" /> Logout
            </button>
          </div>
        </div>
      </header>

      <main className="relative z-10 max-w-7xl mx-auto px-4 sm:px-6 py-6 space-y-6 animate-page-enter">
        {toast && (
          <div className="p-3 rounded-xl bg-jade-500/15 border border-jade-400/40 text-jade-800 dark:text-jade-300 text-xs font-medium flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4" /> {toast}
          </div>
        )}

        <div className="flex flex-wrap gap-2 border-b border-slate-200 dark:border-wisteria-400/15 pb-3">
          {TABS.map(({ id, label, icon: Icon }) => (
            <button
              key={id}
              onClick={() => setTab(id)}
              className={`inline-flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-semibold transition-all ${
                tab === id
                  ? 'bg-gradient-to-r from-iris-500 to-iris-600 text-white shadow-md'
                  : 'bg-white/80 dark:bg-obsidian-800/80 text-slate-700 dark:text-slate-300 border border-slate-200 dark:border-wisteria-400/20 hover:border-iris-400'
              }`}
            >
              <Icon className="w-4 h-4" /> {label}
            </button>
          ))}
        </div>

        {tab === 'overview' && (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="card-medical p-5 space-y-3">
              <h2 className="text-base font-bold text-slate-900 dark:text-white">
                Doctor-Reviewed Assessments
              </h2>
              {data.assessments.length === 0 ? (
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  No genetic assessments logged yet.
                </p>
              ) : (
                data.assessments.map((a) => (
                  <div
                    key={a.id}
                    className="p-4 rounded-xl bg-slate-50 dark:bg-obsidian-900/70 border border-slate-200 dark:border-wisteria-400/15 space-y-2"
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-sm text-slate-900 dark:text-white">
                        {a.condition_name}
                      </span>
                      <StatusBadge status={a.status} />
                    </div>
                    <p className="text-xs text-slate-600 dark:text-slate-300">{a.result_summary}</p>
                    {a.affected_probability !== null && (
                      <div className="flex flex-wrap gap-2 text-[11px] font-semibold">
                        <span className="px-2 py-0.5 rounded bg-rose-500/15 text-rose-700 dark:text-rose-300 border border-rose-400/30">
                          Affected: {a.affected_probability}%
                        </span>
                        <span className="px-2 py-0.5 rounded bg-champagne-500/15 text-amber-800 dark:text-champagne-300 border border-champagne-400/30">
                          Carrier: {a.carrier_probability}%
                        </span>
                        <span className="px-2 py-0.5 rounded bg-jade-500/15 text-jade-700 dark:text-jade-300 border border-jade-400/30">
                          Non-Carrier: {a.unaffected_non_carrier_probability}%
                        </span>
                      </div>
                    )}
                  </div>
                ))
              )}
            </div>

            <div className="card-medical p-5 space-y-3">
              <h2 className="text-base font-bold text-slate-900 dark:text-white">
                Clinician Review Notes
              </h2>
              {data.clinical_notes.length === 0 ? (
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  No clinician notes added yet.
                </p>
              ) : (
                data.clinical_notes.map((n) => (
                  <div
                    key={n.id}
                    className="p-4 rounded-xl bg-jade-500/10 border border-jade-400/30 space-y-1.5"
                  >
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-bold text-jade-800 dark:text-jade-300 capitalize">
                        {n.screening_stage.replaceAll('_', ' ')}
                      </span>
                      <span className="text-[11px] px-2 py-0.5 rounded-full bg-white/80 dark:bg-obsidian-800 border border-jade-400/30 text-jade-700 dark:text-jade-300 font-semibold">
                        {n.review_status}
                      </span>
                    </div>
                    <p className="text-xs text-slate-700 dark:text-slate-200 leading-relaxed">
                      {n.note_text}
                    </p>
                  </div>
                ))
              )}
            </div>
          </div>
        )}

        {tab === 'profile' && (
          <form onSubmit={handleSaveProfile} className="card-medical p-6 space-y-4">
            <h2 className="text-base font-bold text-slate-900 dark:text-white">
              Personal &amp; Partner Genetic Intake
            </h2>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div>
                <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                  Your Age
                </label>
                <input
                  type="number"
                  value={profileForm.age || ''}
                  onChange={(e) => setProfileForm({ ...profileForm, age: e.target.value })}
                  className="w-full px-3 py-2 text-sm border border-slate-200 rounded-xl"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                  Partner Name
                </label>
                <input
                  value={profileForm.partner_name || ''}
                  onChange={(e) => setProfileForm({ ...profileForm, partner_name: e.target.value })}
                  className="w-full px-3 py-2 text-sm border border-slate-200 rounded-xl"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                  Synthetic Phone
                </label>
                <input
                  value={profileForm.contact_phone || ''}
                  onChange={(e) => setProfileForm({ ...profileForm, contact_phone: e.target.value })}
                  className="w-full px-3 py-2 text-sm border border-slate-200 rounded-xl"
                />
              </div>
              <div className="md:col-span-3">
                <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                  Family History Notes
                </label>
                <textarea
                  rows={2}
                  value={profileForm.family_history || ''}
                  onChange={(e) => setProfileForm({ ...profileForm, family_history: e.target.value })}
                  className="w-full px-3 py-2 text-sm border border-slate-200 rounded-xl"
                />
              </div>
            </div>
            <button
              type="submit"
              className="px-5 py-2.5 rounded-xl bg-gradient-to-r from-iris-500 to-iris-600 text-white text-sm font-semibold"
            >
              Save Profile Changes
            </button>
          </form>
        )}

        {tab === 'family' && (
          <div className="space-y-6">
            <div className="card-medical p-5">
              <FamilyTree members={data.family_members} />
            </div>
            <form onSubmit={handleAddFamily} className="card-medical p-5 space-y-4">
              <h3 className="text-sm font-bold text-slate-900 dark:text-white">
                Add Family History Member
              </h3>
              <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
                <input
                  required
                  placeholder="Relative Name"
                  value={familyForm.name}
                  onChange={(e) => setFamilyForm({ ...familyForm, name: e.target.value })}
                  className="px-3 py-2 text-sm border border-slate-200 rounded-xl"
                />
                <input
                  required
                  placeholder="Relationship"
                  value={familyForm.relationship_type}
                  onChange={(e) =>
                    setFamilyForm({ ...familyForm, relationship_type: e.target.value })
                  }
                  className="px-3 py-2 text-sm border border-slate-200 rounded-xl"
                />
                <select
                  value={familyForm.lineage}
                  onChange={(e) => setFamilyForm({ ...familyForm, lineage: e.target.value })}
                  className="px-3 py-2 text-sm border border-slate-200 rounded-xl"
                >
                  <option value="maternal">Maternal</option>
                  <option value="paternal">Paternal</option>
                </select>
                <select
                  value={familyForm.genetic_status}
                  onChange={(e) => setFamilyForm({ ...familyForm, genetic_status: e.target.value })}
                  className="px-3 py-2 text-sm border border-slate-200 rounded-xl"
                >
                  <option value="unknown">Unknown Status</option>
                  <option value="no_known_condition">No Known Condition</option>
                  <option value="confirmed_carrier">Confirmed Carrier</option>
                  <option value="affected">Affected</option>
                </select>
              </div>
              <button
                type="submit"
                className="px-4 py-2 rounded-xl bg-jade-600 text-white text-xs font-semibold"
              >
                Add Relative
              </button>
            </form>
          </div>
        )}

        {tab === 'consent' && (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="card-medical p-5 space-y-4">
              <h2 className="text-base font-bold text-slate-900 dark:text-white">
                Consent-Based Doctor Access
              </h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Grant or revoke access for clinicians to view your genetic profile, family tree, and reports.
              </p>
              {data.consents.map((c) => (
                <div
                  key={c.doctor_id}
                  className="p-4 rounded-xl bg-slate-50 dark:bg-obsidian-900/70 border border-slate-200 dark:border-wisteria-400/20 flex items-center justify-between gap-3"
                >
                  <div>
                    <p className="text-sm font-bold text-slate-900 dark:text-white">{c.doctor_name}</p>
                    <p className="text-xs text-slate-500 dark:text-slate-400">
                      {c.specialty} • {c.clinic_name}
                    </p>
                    <span
                      className={`inline-block mt-1 px-2 py-0.5 rounded-full text-[11px] font-semibold ${
                        c.status === 'granted'
                          ? 'bg-jade-500/15 text-jade-700 dark:text-jade-300'
                          : 'bg-rose-500/15 text-rose-700 dark:text-rose-300'
                      }`}
                    >
                      Status: {c.status}
                    </span>
                  </div>
                  <div className="flex gap-2">
                    {c.status !== 'granted' ? (
                      <button
                        onClick={() => handleConsentToggle(c.doctor_id, 'granted')}
                        className="px-3 py-1.5 rounded-lg bg-jade-600 text-white text-xs font-semibold"
                      >
                        Grant Access
                      </button>
                    ) : (
                      <button
                        onClick={() => handleConsentToggle(c.doctor_id, 'revoked')}
                        className="px-3 py-1.5 rounded-lg bg-rose-600 text-white text-xs font-semibold"
                      >
                        Revoke Access
                      </button>
                    )}
                  </div>
                </div>
              ))}
            </div>

            <div className="card-medical p-5 space-y-4">
              <h2 className="text-base font-bold text-slate-900 dark:text-white flex items-center gap-2">
                <FileUp className="w-4 h-4 text-jade-500" /> Upload Synthetic Lab Report Summary
              </h2>
              <form onSubmit={handleUpload} className="space-y-3">
                <input
                  required
                  placeholder="Report Title (synthetic)"
                  value={uploadForm.title}
                  onChange={(e) => setUploadForm({ ...uploadForm, title: e.target.value })}
                  className="w-full px-3 py-2 text-sm border border-slate-200 rounded-xl"
                />
                <textarea
                  required
                  rows={3}
                  placeholder="Paste synthetic lab report summary (stored encrypted with AES-256-GCM)..."
                  value={uploadForm.summary_text}
                  onChange={(e) => setUploadForm({ ...uploadForm, summary_text: e.target.value })}
                  className="w-full px-3 py-2 text-sm border border-slate-200 rounded-xl"
                />
                <button
                  type="submit"
                  className="px-4 py-2 rounded-xl bg-iris-600 text-white text-xs font-semibold"
                >
                  Save Encrypted Summary
                </button>
              </form>
              <div className="space-y-2 pt-2 border-t border-slate-200 dark:border-wisteria-400/15">
                {data.uploaded_reports.map((u) => (
                  <div
                    key={u.id}
                    className="p-3 rounded-xl bg-slate-50 dark:bg-obsidian-900/70 border border-slate-200 dark:border-wisteria-400/15 text-xs"
                  >
                    <p className="font-bold text-slate-900 dark:text-white">{u.title}</p>
                    <p className="text-slate-600 dark:text-slate-300 mt-1">{u.summary_text}</p>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {tab === 'assistant' && (
          <ChatInterface
            messages={messages}
            suggestedQuestions={[
              'Explain the possible inheritance risk.',
              'What information is missing?',
              'Explain the difference between carrier and affected status.',
            ]}
            onSendMessage={handleSendChat}
            loading={chatLoading}
            ragStatus={ragStatus}
          />
        )}
      </main>
    </div>
  );
}
