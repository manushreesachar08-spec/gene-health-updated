import React, { useEffect, useState } from 'react';
import {
  AlertTriangle,
  Clock,
  Eye,
  FileDown,
  FileText,
  Printer,
  RefreshCw,
  Sparkles,
} from 'lucide-react';
import StatusBadge from '../components/StatusBadge';
import { geneticsAPI, patientsAPI, reportsAPI } from '../services/api';

function downloadBlob(blobData, filename) {
  const blob = new Blob([blobData], { type: 'application/pdf' });
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  a.click();
  window.URL.revokeObjectURL(url);
}

export default function Reports() {
  const [patients, setPatients] = useState([]);
  const [selectedPatientId, setSelectedPatientId] = useState('');
  const [patientDetail, setPatientDetail] = useState(null);
  const [assessments, setAssessments] = useState([]);
  const [selectedAssessmentId, setSelectedAssessmentId] = useState('');
  const [reportHistory, setReportHistory] = useState([]);
  const [activeReport, setActiveReport] = useState(null);
  const [activeReportId, setActiveReportId] = useState(null);
  const [showPreview, setShowPreview] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [downloading, setDownloading] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    patientsAPI
      .list()
      .then((res) => {
        const list = res.data || [];
        setPatients(list);
        if (list.length > 0) setSelectedPatientId(String(list[0].id));
      })
      .catch(() => setError('Failed to load registered patients.'));
  }, []);

  const loadPatientContext = async (patientId) => {
    if (!patientId) return;
    setError('');
    try {
      const [pRes, aRes, hRes] = await Promise.all([
        patientsAPI.get(patientId),
        geneticsAPI.listAssessments(patientId),
        reportsAPI.history(patientId),
      ]);
      setPatientDetail(pRes.data);
      const assessList = aRes.data || [];
      setAssessments(assessList);
      const latestAssessId = assessList.length > 0 ? String(assessList[0].id) : '';
      setSelectedAssessmentId(latestAssessId);

      const historyList = hRes.data || [];
      setReportHistory(historyList);

      if (historyList.length > 0) {
        setActiveReport(historyList[0].report);
        setActiveReportId(historyList[0].report_id);
        setShowPreview(true);
      } else {
        // Automatically generate initial clinical report for newly registered patient
        await handleGenerateClinicalReport(patientId, latestAssessId);
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load patient report data.');
    }
  };

  useEffect(() => {
    if (selectedPatientId) {
      loadPatientContext(selectedPatientId);
    }
  }, [selectedPatientId]);

  const handleGenerateClinicalReport = async (
    patientIdOverride = selectedPatientId,
    assessmentIdOverride = selectedAssessmentId
  ) => {
    if (!patientIdOverride) return;
    setGenerating(true);
    setError('');
    try {
      const payload = {
        patient_id: Number(patientIdOverride),
        assessment_id: assessmentIdOverride ? Number(assessmentIdOverride) : null,
      };
      const res = await reportsAPI.generateClinical(payload);
      setActiveReport(res.data.report);
      setActiveReportId(res.data.report_id);
      setShowPreview(true);

      const [aRes, hRes] = await Promise.all([
        geneticsAPI.listAssessments(patientIdOverride),
        reportsAPI.history(patientIdOverride),
      ]);
      setAssessments(aRes.data || []);
      setReportHistory(hRes.data || []);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to generate clinical report.');
    } finally {
      setGenerating(false);
    }
  };

  const handleDownloadPdf = async () => {
    if (!selectedPatientId) return;
    setDownloading(true);
    setError('');
    try {
      const patient = patientDetail || patients.find((p) => String(p.id) === selectedPatientId);
      if (activeReportId) {
        const res = await reportsAPI.downloadSavedPdf(activeReportId);
        downloadBlob(
          res.data,
          `GenHealth_Report_${patient?.patient_code || selectedPatientId}.pdf`
        );
      } else {
        const payload = {
          patient_id: Number(selectedPatientId),
          assessment_id: selectedAssessmentId ? Number(selectedAssessmentId) : null,
        };
        const res = await reportsAPI.generatePdf(payload);
        downloadBlob(
          res.data,
          `GeneBridge_Assessment_${patient?.patient_code || selectedPatientId}.pdf`
        );
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to download PDF report.');
    } finally {
      setDownloading(false);
    }
  };

  const handlePrint = () => {
    setShowPreview(true);
    setTimeout(() => window.print(), 100);
  };

  const selectedPatient =
    patientDetail || patients.find((p) => String(p.id) === selectedPatientId);
  const pd = activeReport?.patient_details;
  const pmh = activeReport?.personal_medical_history;
  const fh = activeReport?.three_generation_family_history;
  const mp = activeReport?.maternal_paternal_history;
  const gf = activeReport?.genetic_findings_and_carrier_status;
  const hra = activeReport?.hereditary_risk_assessment;
  const probs = activeReport?.inheritance_probabilities;
  const rec = activeReport?.clinical_recommendations;

  return (
    <div className="space-y-6">
      <div className="print:hidden">
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">
          Assessment Reports (PDF)
        </h1>
        <p className="text-sm text-slate-500 dark:text-slate-400 mt-0.5">
          Automatic patient-based clinical decision-support reports powered by the Mendelian Genetic Engine
        </p>
      </div>

      <div className="print:hidden rounded-2xl bg-champagne-500/10 border border-champagne-400/35 p-4 flex items-center gap-3 text-xs text-amber-900 dark:text-champagne-300">
        <AlertTriangle className="w-4 h-4 text-amber-700 shrink-0" />
        <span>
          All generated reports prominently display:{' '}
          <strong>&quot;Educational decision-support prototype. Not a diagnostic report.&quot;</strong>
        </span>
      </div>

      {error && (
        <div className="print:hidden rounded-2xl bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-500/30 p-4 text-xs text-rose-700 dark:text-rose-300">
          {error}
        </div>
      )}

      {/* Controls */}
      <div className="print:hidden card-medical p-6 space-y-5">
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 items-end">
          <div>
            <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
              Select Registered Patient
            </label>
            <select
              value={selectedPatientId}
              onChange={(e) => setSelectedPatientId(e.target.value)}
              className="w-full px-3 py-2.5 text-sm bg-slate-50 border border-slate-200 rounded-xl"
            >
              {patients.length === 0 ? (
                <option value="">No registered patients found</option>
              ) : (
                patients.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.patient_code} — {p.full_name}
                  </option>
                ))
              )}
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
              Select Saved Assessment
            </label>
            <select
              value={selectedAssessmentId}
              onChange={(e) => setSelectedAssessmentId(e.target.value)}
              className="w-full px-3 py-2.5 text-sm bg-slate-50 border border-slate-200 rounded-xl"
            >
              {assessments.length === 0 ? (
                <option value="">Auto-Analyze Stored Patient Data</option>
              ) : (
                assessments.map((a) => (
                  <option key={a.id} value={a.id}>
                    #{a.id} — {a.condition_name} ({a.status})
                  </option>
                ))
              )}
            </select>
          </div>

          <button
            onClick={() => handleGenerateClinicalReport()}
            disabled={generating || !selectedPatientId}
            className="inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 text-white text-sm font-semibold shadow-sm"
          >
            {generating ? (
              <RefreshCw className="w-4 h-4 animate-spin" />
            ) : (
              <Sparkles className="w-4 h-4" />
            )}
            <span>{generating ? 'Generating...' : 'Generate Clinical Report'}</span>
          </button>

          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() => setShowPreview((v) => !v)}
              disabled={!activeReport}
              className="flex-1 inline-flex items-center justify-center gap-1.5 px-3 py-2.5 rounded-xl border border-slate-200 dark:border-wisteria-400/25 bg-white dark:bg-obsidian-800 text-slate-700 dark:text-slate-200 text-xs font-semibold hover:bg-slate-50"
            >
              <Eye className="w-4 h-4" />
              <span>{showPreview ? 'Hide Preview' : 'Preview Report'}</span>
            </button>

            <button
              type="button"
              onClick={handleDownloadPdf}
              disabled={downloading || !selectedPatientId}
              className="flex-1 inline-flex items-center justify-center gap-1.5 px-3 py-2.5 rounded-xl bg-gradient-to-r from-iris-500 to-iris-600 hover:from-iris-400 hover:to-iris-500 disabled:opacity-50 text-white text-xs font-semibold shadow-md"
            >
              <FileDown className="w-4 h-4" />
              <span>{downloading ? 'Building...' : 'Download PDF'}</span>
            </button>

            <button
              type="button"
              onClick={handlePrint}
              disabled={!activeReport}
              className="inline-flex items-center justify-center gap-1.5 px-3 py-2.5 rounded-xl border border-slate-200 dark:border-wisteria-400/25 bg-white dark:bg-obsidian-800 text-slate-700 dark:text-slate-200 text-xs font-semibold hover:bg-slate-50"
            >
              <Printer className="w-4 h-4" />
              <span>Print Report</span>
            </button>
          </div>
        </div>
      </div>

      {/* Full Clinical Report Preview */}
      {showPreview && activeReport && selectedPatient && (
        <div className="card-medical p-6 space-y-6 print:shadow-none print:border-none">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 dark:border-wisteria-400/20 pb-4">
            <div className="flex items-center gap-2.5">
              <FileText className="w-5 h-5 text-teal-600" />
              <div>
                <h2 className="text-lg font-bold text-slate-900 dark:text-white">
                  Clinical Genetic Risk Report — {pd?.patient_code}
                </h2>
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  Generated: {activeReport.generated_at ? new Date(activeReport.generated_at).toLocaleString() : 'Just now'} | Clinician: {pd?.reviewing_clinician}
                </p>
              </div>
            </div>
            <StatusBadge status={pd?.assessment_status || selectedPatient.assessment_status} />
          </div>

          {/* 1. Patient Details */}
          <section className="space-y-2">
            <h3 className="text-xs font-bold uppercase tracking-wider text-iris-600 dark:text-wisteria-300">
              1. Patient Details
            </h3>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3 text-xs bg-slate-50 dark:bg-obsidian-900/60 p-4 rounded-xl border border-slate-200/70 dark:border-wisteria-400/15">
              <p><strong>Full Name:</strong> {pd?.full_name}</p>
              <p><strong>Patient ID:</strong> {pd?.patient_code}</p>
              <p><strong>Age / Gender:</strong> {pd?.age} yrs / {pd?.gender}</p>
              <p><strong>Phone:</strong> {pd?.contact_phone || 'Not Available'}</p>
              <p><strong>Email:</strong> {pd?.contact_email || 'Not Available'}</p>
              <p><strong>Partner:</strong> {pd?.partner_name || 'Not Available'} ({pd?.partner_age} / {pd?.partner_gender})</p>
            </div>
          </section>

          {/* 2. Personal Medical History */}
          <section className="space-y-2">
            <h3 className="text-xs font-bold uppercase tracking-wider text-iris-600 dark:text-wisteria-300">
              2. Personal Medical History
            </h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs bg-slate-50 dark:bg-obsidian-900/60 p-4 rounded-xl border border-slate-200/70 dark:border-wisteria-400/15">
              <p><strong>Known Genetic Conditions:</strong> {pmh?.known_genetic_conditions || 'Not Available'}</p>
              <p><strong>Genetic Test Results:</strong> {pmh?.genetic_test_results || 'Not Available'}</p>
              <p><strong>Patient Carrier Status:</strong> {pmh?.carrier_status || 'Unknown'}</p>
              <p><strong>Partner Carrier Status:</strong> {pmh?.partner_carrier_status || 'Unknown'}</p>
              <p><strong>Partner Medical History:</strong> {pmh?.partner_medical_history || 'Not Available'}</p>
              <p><strong>Unknown / Pending Status:</strong> {pmh?.unknown_genetic_status || 'None recorded'}</p>
            </div>
          </section>

          {/* 3. Three-Generation Family History */}
          <section className="space-y-2">
            <h3 className="text-xs font-bold uppercase tracking-wider text-iris-600 dark:text-wisteria-300">
              3. Three-Generation Family History
            </h3>
            <p className="text-xs text-slate-700 dark:text-slate-300">
              <strong>Summary:</strong> {fh?.summary || 'Not Available'}
            </p>
            {fh?.members?.length > 0 ? (
              <div className="overflow-x-auto rounded-xl border border-slate-200 dark:border-wisteria-400/15">
                <table className="w-full text-xs text-left">
                  <thead className="bg-slate-100 dark:bg-obsidian-900 text-slate-700 dark:text-slate-300">
                    <tr>
                      <th className="p-2.5">Name</th>
                      <th className="p-2.5">Relationship</th>
                      <th className="p-2.5">Lineage</th>
                      <th className="p-2.5">Gen</th>
                      <th className="p-2.5">Condition</th>
                      <th className="p-2.5">Genetic Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-200 dark:divide-wisteria-400/10">
                    {fh.members.map((m, idx) => (
                      <tr key={m.id || idx}>
                        <td className="p-2.5 font-medium">{m.name}</td>
                        <td className="p-2.5">{m.relationship_type}</td>
                        <td className="p-2.5 capitalize">{m.lineage}</td>
                        <td className="p-2.5">Gen {m.generation}</td>
                        <td className="p-2.5">{m.known_condition}</td>
                        <td className="p-2.5">{m.genetic_status}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p className="text-xs text-slate-500">No individual family members recorded (Not Available).</p>
            )}
          </section>

          {/* 4. Maternal & Paternal Genetic History */}
          <section className="space-y-2">
            <h3 className="text-xs font-bold uppercase tracking-wider text-iris-600 dark:text-wisteria-300">
              4. Maternal & Paternal Genetic History
            </h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
              <div className="p-4 rounded-xl bg-slate-50 dark:bg-obsidian-900/60 border border-slate-200/70 dark:border-wisteria-400/15 space-y-1">
                <p className="font-bold text-slate-800 dark:text-slate-200">Maternal Lineage</p>
                <p><strong>Status:</strong> {mp?.maternal_status || 'Unknown'} (Genotype: {mp?.maternal_genotype || 'Unknown'})</p>
                <p>
                  <strong>Relatives:</strong>{' '}
                  {mp?.maternal_members?.length
                    ? mp.maternal_members.map((m) => `${m.name} (${m.relationship_type}: ${m.genetic_status})`).join(', ')
                    : 'Not Available'}
                </p>
              </div>
              <div className="p-4 rounded-xl bg-slate-50 dark:bg-obsidian-900/60 border border-slate-200/70 dark:border-wisteria-400/15 space-y-1">
                <p className="font-bold text-slate-800 dark:text-slate-200">Paternal Lineage</p>
                <p><strong>Status:</strong> {mp?.paternal_status || 'Unknown'} (Genotype: {mp?.paternal_genotype || 'Unknown'})</p>
                <p>
                  <strong>Relatives:</strong>{' '}
                  {mp?.paternal_members?.length
                    ? mp.paternal_members.map((m) => `${m.name} (${m.relationship_type}: ${m.genetic_status})`).join(', ')
                    : 'Not Available'}
                </p>
              </div>
            </div>
          </section>

          {/* 5 & 6 & 7. Genetic Findings, Hereditary Risk & Inheritance Probabilities */}
          <section className="space-y-3">
            <h3 className="text-xs font-bold uppercase tracking-wider text-iris-600 dark:text-wisteria-300">
              5. Genetic Findings, Hereditary Risk & Inheritance Probabilities
            </h3>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
              <div className="p-4 rounded-xl bg-teal-50/70 dark:bg-obsidian-900/60 border border-teal-200/70 dark:border-wisteria-400/15">
                <p className="text-slate-500">Condition & Pattern</p>
                <p className="font-bold text-sm mt-0.5">{gf?.condition_name} ({gf?.gene})</p>
                <p className="text-slate-600 dark:text-slate-400">{gf?.inheritance_pattern}</p>
              </div>
              <div className="p-4 rounded-xl bg-teal-50/70 dark:bg-obsidian-900/60 border border-teal-200/70 dark:border-wisteria-400/15">
                <p className="text-slate-500">Hereditary Risk Assessment</p>
                <p className="font-bold text-sm mt-0.5">{hra?.risk_level}</p>
                <p className="text-slate-600 dark:text-slate-400">
                  {probs?.available ? 'Validated Mendelian Calculation' : 'Insufficient Parental Data'}
                </p>
              </div>
              <div className="p-4 rounded-xl bg-teal-50/70 dark:bg-obsidian-900/60 border border-teal-200/70 dark:border-wisteria-400/15">
                <p className="text-slate-500">Per-Pregnancy Probabilities</p>
                {probs?.available ? (
                  <ul className="mt-1 space-y-0.5 font-medium">
                    <li>Affected: {probs.affected_probability}%</li>
                    <li>Unaffected Carrier: {probs.carrier_probability}%</li>
                    <li>Unaffected Non-Carrier: {probs.unaffected_non_carrier_probability}%</li>
                  </ul>
                ) : (
                  <p className="font-bold text-sm mt-0.5 text-amber-700 dark:text-champagne-300">
                    Not Available (Missing Data)
                  </p>
                )}
              </div>
            </div>
            {gf?.missing_information?.length > 0 && (
              <div className="p-3 rounded-xl bg-amber-50 dark:bg-champagne-500/10 border border-amber-200 dark:border-champagne-400/30 text-xs text-amber-900 dark:text-champagne-300">
                <strong>Missing Information:</strong> {gf.missing_information.join('; ')}
              </div>
            )}
          </section>

          {/* 8. Clinical Recommendations */}
          <section className="space-y-2">
            <h3 className="text-xs font-bold uppercase tracking-wider text-iris-600 dark:text-wisteria-300">
              6. Clinical Recommendations
            </h3>
            <ul className="list-disc pl-5 text-xs text-slate-700 dark:text-slate-300 space-y-1">
              {rec?.screening_options?.map((opt, i) => (
                <li key={i}>{opt}</li>
              ))}
            </ul>
          </section>

          {/* 9. Overall Clinical Summary */}
          <section className="space-y-2">
            <h3 className="text-xs font-bold uppercase tracking-wider text-iris-600 dark:text-wisteria-300">
              7. Overall Clinical Summary
            </h3>
            <p className="text-xs leading-relaxed text-slate-700 dark:text-slate-200 bg-slate-50 dark:bg-obsidian-900/60 p-4 rounded-xl border border-slate-200/70 dark:border-wisteria-400/15">
              {activeReport.overall_clinical_summary}
            </p>
          </section>
        </div>
      )}

      {/* Report History */}
      <div className="print:hidden card-medical p-6 space-y-4">
        <div className="flex items-center gap-2">
          <Clock className="w-4 h-4 text-iris-500" />
          <h3 className="text-sm font-bold text-slate-900 dark:text-white">
            Report History {selectedPatient ? `— ${selectedPatient.full_name}` : ''}
          </h3>
        </div>
        {reportHistory.length === 0 ? (
          <p className="text-xs text-slate-500 dark:text-slate-400">
            No saved clinical reports for this patient yet. Click &quot;Generate Clinical Report&quot; to create one.
          </p>
        ) : (
          <div className="divide-y divide-slate-200 dark:divide-wisteria-400/15">
            {reportHistory.map((item) => (
              <div
                key={item.report_id}
                className="py-3 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2"
              >
                <div>
                  <p className="text-xs font-semibold text-slate-900 dark:text-white">
                    {item.title}
                  </p>
                  <p className="text-[11px] text-slate-500 dark:text-slate-400">
                    Saved: {item.created_at ? new Date(item.created_at).toLocaleString() : 'Unknown'} • {item.file_name}
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={() => {
                      setActiveReport(item.report);
                      setActiveReportId(item.report_id);
                      setShowPreview(true);
                    }}
                    className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg border border-slate-200 dark:border-wisteria-400/25 text-xs font-medium hover:bg-slate-50 dark:hover:bg-obsidian-700"
                  >
                    <Eye className="w-3.5 h-3.5" />
                    <span>Preview</span>
                  </button>
                  <button
                    type="button"
                    onClick={async () => {
                      const res = await reportsAPI.downloadSavedPdf(item.report_id);
                      downloadBlob(res.data, item.file_name);
                    }}
                    className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-iris-500 hover:bg-iris-600 text-white text-xs font-medium"
                  >
                    <FileDown className="w-3.5 h-3.5" />
                    <span>PDF</span>
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
