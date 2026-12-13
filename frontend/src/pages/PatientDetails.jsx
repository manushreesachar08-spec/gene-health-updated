import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import {
  Activity,
  ArrowLeft,
  CheckCircle2,
  ClipboardCheck,
  Cpu,
  FileDown,
  GitFork,
  ShieldAlert,
  User,
  Users,
} from 'lucide-react';
import StatusBadge from '../components/StatusBadge';
import { cdsAPI, geneticsAPI, patientsAPI, reportsAPI } from '../services/api';

export default function PatientDetails() {
  const { id } = useParams();
  const [patient, setPatient] = useState(null);
  const [assessments, setAssessments] = useState([]);
  const [cds, setCds] = useState(null);
  const [loading, setLoading] = useState(true);
  const [downloading, setDownloading] = useState(false);

  const [noteForm, setNoteForm] = useState({
    screening_stage: 'pre_conception_carrier_screening',
    review_status: 'Clinician Reviewed',
    note_text: '',
  });
  const [savingNote, setSavingNote] = useState(false);
  const [noteSaved, setNoteSaved] = useState(false);

  const loadAll = () => {
    setLoading(true);
    Promise.all([
      patientsAPI.get(id),
      geneticsAPI.listAssessments(id),
      cdsAPI.getForPatient(id),
    ])
      .then(([pRes, aRes, cRes]) => {
        setPatient(pRes.data);
        setAssessments(aRes.data || []);
        setCds(cRes.data);
      })
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadAll();
  }, [id]);

  const handleDownloadPdf = async () => {
    if (!patient) return;
    setDownloading(true);
    try {
      const res = await reportsAPI.generatePdf({ patient_id: patient.id });
      const blob = new Blob([res.data], { type: 'application/pdf' });
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `GeneBridge_Assessment_${patient.patient_code}.pdf`;
      a.click();
      window.URL.revokeObjectURL(url);
    } finally {
      setDownloading(false);
    }
  };

  const handleAddNote = async (e) => {
    e.preventDefault();
    setSavingNote(true);
    setNoteSaved(false);
    try {
      await cdsAPI.addNote(id, noteForm);
      setNoteForm({ ...noteForm, note_text: '' });
      setNoteSaved(true);
      loadAll();
    } finally {
      setSavingNote(false);
    }
  };

  if (loading) {
    return <div className="p-8 text-sm text-slate-500">Loading patient profile &amp; CDS...</div>;
  }

  if (!patient) {
    return <div className="p-8 text-sm text-rose-600">Patient record not found or consent revoked.</div>;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div className="flex items-center gap-3">
          <Link
            to="/patients"
            className="p-2 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 text-slate-600"
          >
            <ArrowLeft className="w-4 h-4" />
          </Link>
          <div>
            <div className="flex items-center gap-3">
              <h1 className="text-2xl font-bold text-slate-900 dark:text-white">{patient.full_name}</h1>
              <span className="font-mono text-xs font-bold px-2.5 py-1 rounded-lg bg-iris-500/15 text-iris-700 dark:text-wisteria-200 border border-iris-400/30">
                {patient.patient_code}
              </span>
              <StatusBadge status={patient.assessment_status} />
            </div>
            <p className="text-sm text-slate-500 dark:text-slate-400 mt-0.5">
              Synthetic Pre-Conception Patient, Partner &amp; Clinical Decision Support Profile
            </p>
          </div>
        </div>

        <div className="flex flex-wrap gap-2">
          <Link
            to={`/family-tree?patient=${patient.id}`}
            className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl bg-white border border-slate-200 hover:bg-slate-50 text-sm font-medium text-slate-700"
          >
            <GitFork className="w-4 h-4 text-teal-600" />
            <span>Family Tree</span>
          </Link>
          <Link
            to={`/genetic-analysis?patient=${patient.id}`}
            className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl bg-teal-600 hover:bg-teal-700 text-white text-sm font-semibold"
          >
            <Activity className="w-4 h-4" />
            <span>Run Risk Analysis</span>
          </Link>
          <button
            onClick={handleDownloadPdf}
            disabled={downloading}
            className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl bg-navy-900 hover:bg-navy-800 text-white text-sm font-semibold"
          >
            <FileDown className="w-4 h-4" />
            <span>{downloading ? 'Generating...' : 'Download PDF'}</span>
          </button>
        </div>
      </div>

      {/* Patient & Partner Info */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="card-medical p-5 space-y-3">
          <div className="flex items-center gap-2 text-teal-700 font-bold text-sm">
            <User className="w-4 h-4" /> Patient Information
          </div>
          <dl className="grid grid-cols-2 gap-y-2.5 text-sm">
            <dt className="text-slate-500">Age / Gender</dt>
            <dd className="font-medium text-slate-900">{patient.age} yrs / {patient.gender}</dd>
            <dt className="text-slate-500">Contact (Encrypted at rest)</dt>
            <dd className="font-medium text-slate-900">{patient.contact_phone || 'N/A'}</dd>
            <dt className="text-slate-500">Email</dt>
            <dd className="font-medium text-slate-900">{patient.contact_email || 'N/A'}</dd>
            <dt className="text-slate-500">Carrier Status</dt>
            <dd className="font-semibold text-slate-900 capitalize">{patient.carrier_status}</dd>
          </dl>
        </div>

        <div className="card-medical p-5 space-y-3">
          <div className="flex items-center gap-2 text-sky-700 font-bold text-sm">
            <Users className="w-4 h-4" /> Partner Information
          </div>
          <dl className="grid grid-cols-2 gap-y-2.5 text-sm">
            <dt className="text-slate-500">Partner Name</dt>
            <dd className="font-medium text-slate-900">{patient.partner_name || 'Not recorded'}</dd>
            <dt className="text-slate-500">Age / Gender</dt>
            <dd className="font-medium text-slate-900">
              {patient.partner_age ? `${patient.partner_age} yrs` : 'N/A'} / {patient.partner_gender || 'N/A'}
            </dd>
            <dt className="text-slate-500">Partner Carrier Status</dt>
            <dd className="font-semibold text-slate-900 capitalize">{patient.partner_carrier_status}</dd>
            <dt className="text-slate-500">Medical History</dt>
            <dd className="text-slate-700">{patient.partner_medical_history || 'None documented'}</dd>
          </dl>
        </div>
      </div>

      {/* Clinical Decision Support: Screening Taxonomy + Experimental ML Ranking */}
      {cds && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="card-medical p-5 space-y-3">
            <div className="flex items-center gap-2 text-navy-900 font-bold text-sm">
              <ClipboardCheck className="w-4 h-4 text-teal-600" />
              <span>Evidence-Based Screening vs. Diagnostic Considerations</span>
            </div>
            <div className="space-y-2.5 text-xs">
              <div className="p-3 rounded-xl bg-teal-50/70 border border-teal-200">
                <p className="font-bold text-teal-900">1. Pre-Conception Carrier Screening</p>
                <p className="text-teal-800 mt-1">
                  {cds.screening_taxonomy.pre_conception_carrier_screening[0]}
                </p>
              </div>
              <div className="p-3 rounded-xl bg-sky-50/70 border border-sky-200">
                <p className="font-bold text-sky-900">2. Prenatal Screening (Risk Estimation)</p>
                <p className="text-sky-800 mt-1">
                  {cds.screening_taxonomy.prenatal_screening[0]}
                </p>
              </div>
              <div className="p-3 rounded-xl bg-indigo-50/70 border border-indigo-200">
                <p className="font-bold text-indigo-900">3. Prenatal Diagnostic Testing (Confirmatory)</p>
                <p className="text-indigo-800 mt-1">
                  {cds.screening_taxonomy.prenatal_diagnostic_testing[0]}
                </p>
              </div>
            </div>
          </div>

          <div className="card-medical p-5 space-y-3">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2 text-navy-900 font-bold text-sm">
                <Cpu className="w-4 h-4 text-sky-600" />
                <span>Experimental ML Condition Ranking (Synthetic)</span>
              </div>
              <span className="text-[10px] px-2 py-0.5 rounded-full bg-amber-100 text-amber-800 font-semibold">
                Non-Overriding
              </span>
            </div>
            <p className="text-[11px] text-slate-500">
              {cds.experimental_ml_ranking?.disclaimer}
            </p>
            <div className="space-y-1.5 max-h-48 overflow-y-auto">
              {(cds.experimental_ml_ranking?.rankings || []).slice(0, 4).map((r) => (
                <div
                  key={r.condition_key}
                  className="flex items-center justify-between p-2.5 rounded-xl bg-slate-50 border border-slate-200 text-xs"
                >
                  <div>
                    <span className="font-semibold text-slate-900">{r.condition_name}</span>
                    <span className="ml-2 text-slate-500">({r.inheritance_pattern})</span>
                  </div>
                  <span className="font-mono font-bold text-teal-700">
                    RF: {r.rf_predicted_tier} ({r.experimental_priority_score})
                  </span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Clinician Review Notes (AES-256-GCM Encrypted) */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <form onSubmit={handleAddNote} className="card-medical p-5 space-y-3">
          <h2 className="text-sm font-bold text-slate-900">
            Add Encrypted Clinician Review Note
          </h2>
          {noteSaved && (
            <div className="p-2.5 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs flex items-center gap-1.5">
              <CheckCircle2 className="w-4 h-4" /> Clinical note encrypted &amp; saved.
            </div>
          )}
          <div className="grid grid-cols-2 gap-3">
            <select
              value={noteForm.screening_stage}
              onChange={(e) => setNoteForm({ ...noteForm, screening_stage: e.target.value })}
              className="px-3 py-2 text-xs border border-slate-200 rounded-xl"
            >
              <option value="pre_conception_carrier_screening">Pre-Conception Carrier Screening</option>
              <option value="prenatal_screening">Prenatal Screening</option>
              <option value="prenatal_diagnostic_testing">Prenatal Diagnostic Testing</option>
              <option value="general_counseling">General Genetic Counseling</option>
            </select>
            <select
              value={noteForm.review_status}
              onChange={(e) => setNoteForm({ ...noteForm, review_status: e.target.value })}
              className="px-3 py-2 text-xs border border-slate-200 rounded-xl"
            >
              <option value="Clinician Reviewed">Clinician Reviewed</option>
              <option value="Follow-up Recommended">Follow-up Recommended</option>
              <option value="Pending Review">Pending Review</option>
            </select>
          </div>
          <textarea
            required
            rows={3}
            value={noteForm.note_text}
            onChange={(e) => setNoteForm({ ...noteForm, note_text: e.target.value })}
            placeholder="Enter clinician review summary, partner testing recommendation, or counseling notes..."
            className="w-full px-3 py-2 text-sm border border-slate-200 rounded-xl"
          />
          <button
            type="submit"
            disabled={savingNote}
            className="px-4 py-2 rounded-xl bg-teal-600 hover:bg-teal-700 text-white text-xs font-semibold"
          >
            {savingNote ? 'Saving...' : 'Save Clinician Review'}
          </button>
        </form>

        <div className="card-medical p-5 space-y-3">
          <h2 className="text-sm font-bold text-slate-900">Recorded Clinician Notes</h2>
          {!cds?.clinical_notes?.length ? (
            <p className="text-xs text-slate-500">No clinician notes recorded yet.</p>
          ) : (
            <div className="space-y-2.5 max-h-56 overflow-y-auto">
              {cds.clinical_notes.map((n) => (
                <div key={n.id} className="p-3 rounded-xl bg-slate-50 border border-slate-200 text-xs">
                  <div className="flex items-center justify-between mb-1">
                    <span className="font-bold text-teal-800 capitalize">
                      {n.screening_stage.replaceAll('_', ' ')}
                    </span>
                    <span className="px-2 py-0.5 rounded bg-white border border-slate-200 font-semibold text-slate-700">
                      {n.review_status}
                    </span>
                  </div>
                  <p className="text-slate-700">{n.note_text}</p>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Assessment History */}
      <div className="card-medical p-5">
        <h2 className="text-base font-bold text-slate-900 mb-3">Saved Genetic Assessments</h2>
        {assessments.length === 0 ? (
          <p className="text-sm text-slate-500">No genetic assessments calculated yet.</p>
        ) : (
          <div className="space-y-3">
            {assessments.map((a) => (
              <div
                key={a.id}
                className="p-4 rounded-xl bg-slate-50 border border-slate-200 flex flex-col md:flex-row md:items-center justify-between gap-3"
              >
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-bold text-slate-900 text-sm">{a.condition_name}</span>
                    <span className="text-xs text-slate-500">({a.inheritance_pattern})</span>
                    <StatusBadge status={a.status} />
                  </div>
                  <p className="text-xs text-slate-600 mt-1">{a.result_summary}</p>
                </div>
                {a.affected_probability !== null && (
                  <div className="flex gap-2 shrink-0 text-xs font-semibold">
                    <span className="px-2.5 py-1 rounded-lg bg-rose-50 text-rose-700 border border-rose-200">
                      Affected: {a.affected_probability}%
                    </span>
                    <span className="px-2.5 py-1 rounded-lg bg-amber-50 text-amber-700 border border-amber-200">
                      Carrier: {a.carrier_probability}%
                    </span>
                    <span className="px-2.5 py-1 rounded-lg bg-emerald-50 text-emerald-700 border border-emerald-200">
                      Non-carrier: {a.unaffected_non_carrier_probability}%
                    </span>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
