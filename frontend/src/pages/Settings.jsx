import React, { useEffect, useState } from 'react';
import { BarChart3, CheckCircle2, Cpu, FileClock, ShieldCheck, UserCog } from 'lucide-react';
import { auditAPI, authAPI, mlAPI } from '../services/api';

export default function Settings({ onDoctorUpdated }) {
  const [form, setForm] = useState({
    full_name: '',
    specialty: '',
    medical_license_id: '',
    clinic_name: '',
    phone: '',
  });
  const [email, setEmail] = useState('');
  const [saved, setSaved] = useState(false);
  const [mlMetrics, setMlMetrics] = useState(null);
  const [auditLogs, setAuditLogs] = useState([]);

  useEffect(() => {
    authAPI.me().then((res) => {
      const d = res.data;
      setEmail(d.email);
      setForm({
        full_name: d.full_name || '',
        specialty: d.specialty || '',
        medical_license_id: d.medical_license_id || '',
        clinic_name: d.clinic_name || '',
        phone: d.phone || '',
      });
    });
    mlAPI.getMetrics().then((res) => setMlMetrics(res.data)).catch(() => {});
    auditAPI.getLogs(15).then((res) => setAuditLogs(res.data?.logs || [])).catch(() => {});
  }, []);

  const handleSave = async (e) => {
    e.preventDefault();
    setSaved(false);
    const res = await authAPI.updateProfile(form);
    localStorage.setItem('genebridge_doctor', JSON.stringify(res.data));
    if (onDoctorUpdated) onDoctorUpdated(res.data);
    setSaved(true);
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">
          Doctor Profile, ML Metrics &amp; Security Audit Logs
        </h1>
        <p className="text-sm text-slate-500 dark:text-slate-400 mt-0.5">
          Manage clinician profile, inspect synthetic ML benchmark metrics, and review audit logs
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <form onSubmit={handleSave} className="lg:col-span-2 card-medical p-6 space-y-4">
          <div className="flex items-center gap-2 text-navy-900 font-bold text-sm">
            <UserCog className="w-4 h-4 text-teal-600" />
            <span>Clinician Profile</span>
          </div>

          {saved && (
            <div className="p-3 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4" /> Profile updated in SQLite.
            </div>
          )}

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Full Name</label>
              <input
                required
                value={form.full_name}
                onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                className="w-full px-3 py-2 text-sm border border-slate-200 rounded-xl"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Account Email (read-only)
              </label>
              <input
                disabled
                value={email}
                className="w-full px-3 py-2 text-sm border border-slate-200 rounded-xl bg-slate-100 text-slate-500"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Specialty</label>
              <input
                value={form.specialty}
                onChange={(e) => setForm({ ...form, specialty: e.target.value })}
                className="w-full px-3 py-2 text-sm border border-slate-200 rounded-xl"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Demo License ID
              </label>
              <input
                value={form.medical_license_id}
                onChange={(e) => setForm({ ...form, medical_license_id: e.target.value })}
                className="w-full px-3 py-2 text-sm border border-slate-200 rounded-xl"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Clinic Name</label>
              <input
                value={form.clinic_name}
                onChange={(e) => setForm({ ...form, clinic_name: e.target.value })}
                className="w-full px-3 py-2 text-sm border border-slate-200 rounded-xl"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Phone</label>
              <input
                value={form.phone}
                onChange={(e) => setForm({ ...form, phone: e.target.value })}
                className="w-full px-3 py-2 text-sm border border-slate-200 rounded-xl"
              />
            </div>
          </div>

          <button
            type="submit"
            className="px-5 py-2.5 rounded-xl bg-teal-600 hover:bg-teal-700 text-white text-sm font-semibold"
          >
            Save Profile Changes
          </button>
        </form>

        <div className="space-y-4">
          <div className="card-medical p-5 space-y-2">
            <div className="flex items-center gap-2 text-sm font-bold text-slate-900">
              <ShieldCheck className="w-4 h-4 text-teal-600" />
              <span>Security Controls Active</span>
            </div>
            <ul className="text-xs text-slate-600 space-y-1 list-disc list-inside">
              <li>PBKDF2-HMAC-SHA256 salted passwords</li>
              <li>Role-based JWT (Doctor vs. Patient)</li>
              <li>Consent-enforced record access</li>
              <li>AES-256-GCM field-level encryption</li>
              <li>Immutable audit logging &amp; rate limiting</li>
            </ul>
          </div>

          {mlMetrics?.available && (
            <div className="card-medical p-5 space-y-2">
              <div className="flex items-center gap-2 text-sm font-bold text-slate-900">
                <BarChart3 className="w-4 h-4 text-sky-600" />
                <span>ML Synthetic Benchmark</span>
              </div>
              <p className="text-[11px] text-slate-500">
                Evaluated on {mlMetrics.dataset_summary?.test_rows} synthetic test rows (0 leakage groups):
              </p>
              <div className="text-xs space-y-1">
                <p>
                  <strong>Random Forest:</strong> Acc {mlMetrics.models.random_forest.accuracy} / F1{' '}
                  {mlMetrics.models.random_forest.f1_macro}
                </p>
                <p>
                  <strong>Logistic Regression:</strong> Acc{' '}
                  {mlMetrics.models.logistic_regression.accuracy} / F1{' '}
                  {mlMetrics.models.logistic_regression.f1_macro}
                </p>
                <p>
                  <strong>Rule Baseline:</strong> Acc{' '}
                  {mlMetrics.models.rule_based_baseline.accuracy} / F1{' '}
                  {mlMetrics.models.rule_based_baseline.f1_macro}
                </p>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Audit Logs Table */}
      <div className="card-medical p-5 space-y-3">
        <div className="flex items-center gap-2 text-sm font-bold text-slate-900">
          <FileClock className="w-4 h-4 text-teal-600" />
          <span>Recent Security &amp; Clinical Audit Trail</span>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="border-b border-slate-200 text-slate-500 uppercase bg-slate-50">
                <th className="py-2.5 px-3">Role</th>
                <th className="py-2.5 px-3">Actor</th>
                <th className="py-2.5 px-3">Action</th>
                <th className="py-2.5 px-3">Resource</th>
                <th className="py-2.5 px-3">Outcome</th>
                <th className="py-2.5 px-3">Timestamp (UTC)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {auditLogs.map((log) => (
                <tr key={log.id}>
                  <td className="py-2 px-3 font-semibold capitalize">{log.actor_role}</td>
                  <td className="py-2 px-3 text-slate-600">{log.actor_email}</td>
                  <td className="py-2 px-3 font-mono text-teal-700">{log.action}</td>
                  <td className="py-2 px-3 text-slate-600">
                    {log.resource_type} ({log.resource_id})
                  </td>
                  <td className="py-2 px-3">
                    <span
                      className={`px-2 py-0.5 rounded-full font-semibold ${
                        log.outcome === 'success'
                          ? 'bg-emerald-50 text-emerald-700'
                          : 'bg-rose-50 text-rose-700'
                      }`}
                    >
                      {log.outcome}
                    </span>
                  </td>
                  <td className="py-2 px-3 text-slate-500">{log.created_at.slice(0, 19)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
