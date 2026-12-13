import React, { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { AlertTriangle, Calculator, CheckCircle2, ShieldAlert } from 'lucide-react';
import PunnettSquare from '../components/PunnettSquare';
import { geneticsAPI, patientsAPI } from '../services/api';

export default function GeneticAnalysis() {
  const [searchParams] = useSearchParams();
  const [patients, setPatients] = useState([]);
  const [conditions, setConditions] = useState([]);

  const [selectedPatientId, setSelectedPatientId] = useState('');
  const [conditionKey, setConditionKey] = useState('beta_thalassemia');
  const [motherStatus, setMotherStatus] = useState('carrier');
  const [fatherStatus, setFatherStatus] = useState('carrier');
  const [saveAssessment, setSaveAssessment] = useState(true);

  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    Promise.all([patientsAPI.list(), geneticsAPI.getConditions()]).then(([pRes, cRes]) => {
      const pList = pRes.data || [];
      setPatients(pList);
      setConditions(cRes.data?.conditions || []);

      const paramId = searchParams.get('patient');
      const initial =
        pList.find((p) => String(p.id) === paramId) || pList[0];
      if (initial) {
        setSelectedPatientId(String(initial.id));
        setConditionKey(initial.primary_condition_interest || 'beta_thalassemia');
        setMotherStatus(initial.carrier_status || 'unknown');
        setFatherStatus(initial.partner_carrier_status || 'unknown');
      }
    });
  }, []);

  const handlePatientChange = (pid) => {
    setSelectedPatientId(pid);
    const p = patients.find((item) => String(item.id) === pid);
    if (p) {
      setConditionKey(p.primary_condition_interest || 'beta_thalassemia');
      setMotherStatus(p.carrier_status || 'unknown');
      setFatherStatus(p.partner_carrier_status || 'unknown');
    }
    setResult(null);
  };

  const handleCalculate = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await geneticsAPI.calculate({
        patient_id: selectedPatientId ? Number(selectedPatientId) : null,
        condition_key: conditionKey,
        mother_status: motherStatus,
        father_status: fatherStatus,
        save_assessment: saveAssessment,
      });
      setResult(res.data);
    } finally {
      setLoading(false);
    }
  };

  const selectedCondition = conditions.find((c) => c.condition_key === conditionKey);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">
          Mendelian Genetic Risk Analysis
        </h1>
        <p className="text-sm text-slate-500 dark:text-slate-400 mt-0.5">
          Deterministic Python inheritance engine with missing-information guardrails and Punnett square
        </p>
      </div>

      {/* Input Form Card */}
      <form onSubmit={handleCalculate} className="card-medical p-6 space-y-5">
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Select Patient / Couple
            </label>
            <select
              value={selectedPatientId}
              onChange={(e) => handlePatientChange(e.target.value)}
              className="w-full px-3 py-2.5 text-sm bg-slate-50 border border-slate-200 rounded-xl"
            >
              {patients.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.patient_code} — {p.full_name}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Genetic Condition
            </label>
            <select
              value={conditionKey}
              onChange={(e) => {
                setConditionKey(e.target.value);
                setResult(null);
              }}
              className="w-full px-3 py-2.5 text-sm bg-slate-50 border border-slate-200 rounded-xl"
            >
              {conditions.map((c) => (
                <option key={c.condition_key} value={c.condition_key}>
                  {c.condition_name} ({c.inheritance_pattern})
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Maternal Genetic Status
            </label>
            <select
              value={motherStatus}
              onChange={(e) => setMotherStatus(e.target.value)}
              className="w-full px-3 py-2.5 text-sm bg-slate-50 border border-slate-200 rounded-xl"
            >
              <option value="carrier">Confirmed Carrier (Aa)</option>
              <option value="affected">Affected (aa)</option>
              <option value="non_carrier">Not Affected &amp; Not Carrier (AA)</option>
              <option value="unknown">Unknown Status</option>
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Paternal Genetic Status
            </label>
            <select
              value={fatherStatus}
              onChange={(e) => setFatherStatus(e.target.value)}
              className="w-full px-3 py-2.5 text-sm bg-slate-50 border border-slate-200 rounded-xl"
            >
              <option value="carrier">Confirmed Carrier (Aa)</option>
              <option value="affected">Affected (aa)</option>
              <option value="non_carrier">Not Affected &amp; Not Carrier (AA)</option>
              <option value="unknown">Unknown Status</option>
            </select>
          </div>
        </div>

        {selectedCondition && !selectedCondition.supported_in_mvp && (
          <div className="p-3.5 rounded-xl bg-slate-100 border border-slate-300 text-xs text-slate-700 flex items-center gap-2">
            <ShieldAlert className="w-4 h-4 text-slate-600 shrink-0" />
            <span>
              <strong>Future Feature Placeholder:</strong> {selectedCondition.condition_name} follows{' '}
              {selectedCondition.inheritance_pattern} inheritance. The engine intentionally blocks
              applying autosomal recessive math to non-AR disorders.
            </span>
          </div>
        )}

        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pt-2">
          <label className="inline-flex items-center gap-2 text-xs text-slate-600">
            <input
              type="checkbox"
              checked={saveAssessment}
              onChange={(e) => setSaveAssessment(e.target.checked)}
              className="rounded border-slate-300 text-teal-600"
            />
            <span>Save assessment to patient record (SQLite)</span>
          </label>

          <button
            type="submit"
            disabled={loading}
            className="inline-flex items-center justify-center gap-2 px-5 py-2.5 rounded-xl bg-gradient-to-r from-iris-500 to-iris-600 hover:from-iris-400 hover:to-iris-500 text-white text-sm font-semibold shadow-md"
          >
            <Calculator className="w-4 h-4" />
            <span>{loading ? 'Calculating...' : 'Calculate Mendelian Risk'}</span>
          </button>
        </div>
      </form>

      {/* Results Panel */}
      {result && (
        <div className="space-y-6">
          {result.calculation_status === 'insufficient_information' && (
            <div className="rounded-2xl bg-amber-50 border-2 border-amber-300 p-5 flex items-start gap-3">
              <AlertTriangle className="w-6 h-6 text-amber-600 shrink-0 mt-0.5" />
              <div>
                <h3 className="text-base font-bold text-amber-900">
                  Insufficient Genetic Information — Calculation Withheld
                </h3>
                <p className="text-sm text-amber-800 mt-1">{result.clinical_summary}</p>
                <ul className="mt-2 list-disc list-inside text-xs text-amber-900 space-y-1">
                  {result.missing_information.map((m, idx) => (
                    <li key={idx}>{m}</li>
                  ))}
                </ul>
              </div>
            </div>
          )}

          {result.calculation_status === 'unsupported_future_model' && (
            <div className="rounded-2xl bg-slate-100 border-2 border-slate-300 p-5 flex items-start gap-3">
              <ShieldAlert className="w-6 h-6 text-slate-700 shrink-0 mt-0.5" />
              <div>
                <h3 className="text-base font-bold text-slate-900">
                  Future Inheritance Model ({result.inheritance_pattern})
                </h3>
                <p className="text-sm text-slate-700 mt-1">{result.clinical_summary}</p>
              </div>
            </div>
          )}

          {result.calculation_status === 'completed' && (
            <div className="card-medical p-6 space-y-6">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 pb-4 border-b border-slate-200">
                <div>
                  <div className="flex items-center gap-2">
                    <CheckCircle2 className="w-5 h-5 text-jade-500 dark:text-jade-400" />
                    <h2 className="text-lg font-bold text-slate-900 dark:text-white">
                      {result.condition_name} ({result.gene}) — {result.inheritance_pattern}
                    </h2>
                  </div>
                  <p className="text-sm text-slate-600 dark:text-slate-300 mt-1">
                    {result.clinical_summary}
                  </p>
                </div>
              </div>

              {/* Probability Cards */}
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                <div className="rounded-2xl bg-rose-50 border border-rose-200 p-4 text-center">
                  <p className="text-xs font-bold uppercase text-rose-700">Affected (aa)</p>
                  <p className="text-3xl font-bold text-rose-900 mt-1">
                    {result.affected_probability}%
                  </p>
                  <p className="text-xs text-rose-700 mt-1">Per pregnancy</p>
                </div>
                <div className="rounded-2xl bg-amber-50 border border-amber-200 p-4 text-center">
                  <p className="text-xs font-bold uppercase text-amber-700">
                    Unaffected Carrier (Aa)
                  </p>
                  <p className="text-3xl font-bold text-amber-900 mt-1">
                    {result.carrier_probability}%
                  </p>
                  <p className="text-xs text-amber-700 mt-1">Per pregnancy</p>
                </div>
                <div className="rounded-2xl bg-emerald-50 border border-emerald-200 p-4 text-center">
                  <p className="text-xs font-bold uppercase text-emerald-700">
                    Not Affected &amp; Not Carrier (AA)
                  </p>
                  <p className="text-3xl font-bold text-emerald-900 mt-1">
                    {result.unaffected_non_carrier_probability}%
                  </p>
                  <p className="text-xs text-emerald-700 mt-1">Per pregnancy</p>
                </div>
              </div>

              {/* Punnett Square */}
              <PunnettSquare
                punnettSquare={result.punnett_square}
                maternalAlleles={result.maternal_alleles}
                paternalAlleles={result.paternal_alleles}
                motherGenotype={result.mother_genotype}
                fatherGenotype={result.father_genotype}
              />

              {/* Sex-Stratified Risk Summary for X-Linked Recessive */}
              {result.sex_stratified_summary &&
                Object.keys(result.sex_stratified_summary).length > 0 && (
                  <div className="rounded-2xl bg-sky-50/70 border border-sky-200 p-4">
                    <h4 className="text-xs font-bold uppercase tracking-wider text-sky-900 mb-2">
                      X-Linked Sex-Stratified Outcome Breakdown
                    </h4>
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs text-slate-700">
                      <div className="bg-white rounded-xl p-3 border border-sky-100">
                        <p className="font-bold text-slate-900">Biological Male Offspring (XY)</p>
                        <p className="mt-1">
                          Affected: <strong>{result.sex_stratified_summary.male_affected_percent}%</strong>{' '}
                          | Unaffected:{' '}
                          <strong>{result.sex_stratified_summary.male_unaffected_percent}%</strong>
                        </p>
                      </div>
                      <div className="bg-white rounded-xl p-3 border border-sky-100">
                        <p className="font-bold text-slate-900">Biological Female Offspring (XX)</p>
                        <p className="mt-1">
                          Carrier: <strong>{result.sex_stratified_summary.female_carrier_percent}%</strong>{' '}
                          | Affected:{' '}
                          <strong>{result.sex_stratified_summary.female_affected_percent}%</strong>{' '}
                          | Non-Carrier:{' '}
                          <strong>{result.sex_stratified_summary.female_non_carrier_percent}%</strong>
                        </p>
                      </div>
                    </div>
                  </div>
                )}
            </div>
          )}

          {/* Clinical Rules, Screening Options & Limitations */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="card-medical p-5 space-y-3">
              <h3 className="text-sm font-bold text-slate-900">
                Screening Options for Clinician Review
              </h3>
              <ul className="space-y-2 text-xs text-slate-700">
                {result.screening_options.map((opt, idx) => (
                  <li key={idx} className="p-2.5 rounded-xl bg-sky-50/70 border border-sky-200/70">
                    {opt}
                  </li>
                ))}
              </ul>
            </div>

            <div className="card-medical p-5 space-y-3">
              <h3 className="text-sm font-bold text-slate-900">
                Model Assumptions, Independence &amp; Limitations
              </h3>
              <p className="text-xs font-semibold text-teal-800 bg-teal-50 border border-teal-200 rounded-xl p-3">
                {result.per_pregnancy_statement}
              </p>
              <p className="text-xs text-amber-900 bg-amber-50 border border-amber-200 rounded-xl p-3">
                {result.family_history_note}
              </p>
              <ul className="list-disc list-inside text-xs text-slate-600 space-y-1">
                {result.assumptions_and_limitations.map((item, idx) => (
                  <li key={idx}>{item}</li>
                ))}
              </ul>
              <p className="text-[11px] font-semibold text-slate-500 pt-1">{result.disclaimer}</p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
