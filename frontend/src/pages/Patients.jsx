import React, { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { AlertCircle, Plus, Search, X } from 'lucide-react';
import PatientTable from '../components/PatientTable';
import { patientsAPI } from '../services/api';

const EMPTY_FORM = {
  patient_code: '',
  full_name: '',
  age: 28,
  gender: 'Female',
  contact_phone: '',
  contact_email: '',
  address: '',
  partner_name: '',
  partner_age: 30,
  partner_gender: 'Male',
  partner_medical_history: '',
  known_genetic_conditions: 'None documented',
  carrier_status: 'unknown',
  partner_carrier_status: 'unknown',
  genetic_test_results: '',
  unknown_genetic_status: '',
  family_history: '',
  primary_condition_interest: 'beta_thalassemia',
  assessment_status: 'Requires Review',
};

export default function Patients() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [patients, setPatients] = useState([]);
  const [search, setSearch] = useState(searchParams.get('q') || '');
  const [statusFilter, setStatusFilter] = useState('All');
  const [loading, setLoading] = useState(true);

  const [modalOpen, setModalOpen] = useState(searchParams.get('add') === '1');
  const [editingPatient, setEditingPatient] = useState(null);
  const [form, setForm] = useState(EMPTY_FORM);
  const [formError, setFormError] = useState('');
  const [saving, setSaving] = useState(false);

  const [deleteTarget, setDeleteTarget] = useState(null);

  const loadPatients = async (q = search, status = statusFilter) => {
    setLoading(true);
    try {
      const res = await patientsAPI.list({
        q: q || undefined,
        status: status !== 'All' ? status : undefined,
      });
      setPatients(res.data || []);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadPatients();
  }, [statusFilter]);

  useEffect(() => {
    if (searchParams.get('add') === '1') {
      openCreateModal();
      setSearchParams({});
    }
  }, [searchParams]);

  const openCreateModal = () => {
    setEditingPatient(null);
    setForm(EMPTY_FORM);
    setFormError('');
    setModalOpen(true);
  };

  const openEditModal = (patient) => {
    setEditingPatient(patient);
    setForm({
      patient_code: patient.patient_code || '',
      full_name: patient.full_name || '',
      age: patient.age ?? 28,
      gender: patient.gender || 'Female',
      contact_phone: patient.contact_phone || '',
      contact_email: patient.contact_email || '',
      address: patient.address || '',
      partner_name: patient.partner_name || '',
      partner_age: patient.partner_age ?? 30,
      partner_gender: patient.partner_gender || 'Male',
      partner_medical_history: patient.partner_medical_history || '',
      known_genetic_conditions: patient.known_genetic_conditions || '',
      carrier_status: patient.carrier_status || 'unknown',
      partner_carrier_status: patient.partner_carrier_status || 'unknown',
      genetic_test_results: patient.genetic_test_results || '',
      unknown_genetic_status: patient.unknown_genetic_status || '',
      family_history: patient.family_history || '',
      primary_condition_interest: patient.primary_condition_interest || 'beta_thalassemia',
      assessment_status: patient.assessment_status || 'Requires Review',
    });
    setFormError('');
    setModalOpen(true);
  };

  const handleSave = async (e) => {
    e.preventDefault();
    setFormError('');
    setSaving(true);
    try {
      const payload = {
        ...form,
        age: Number(form.age),
        partner_age: form.partner_age ? Number(form.partner_age) : null,
      };
      if (editingPatient) {
        delete payload.patient_code;
        await patientsAPI.update(editingPatient.id, payload);
      } else {
        await patientsAPI.create(payload);
      }
      setModalOpen(false);
      await loadPatients();
    } catch (err) {
      setFormError(err.response?.data?.detail || 'Failed to save patient record.');
    } finally {
      setSaving(false);
    }
  };

  const confirmDelete = async () => {
    if (!deleteTarget) return;
    await patientsAPI.remove(deleteTarget.id);
    setDeleteTarget(null);
    await loadPatients();
  };

  const handleSearchSubmit = (e) => {
    e.preventDefault();
    loadPatients(search, statusFilter);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Patient Management</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-0.5">
            Register synthetic couple records, partner history, and genetic screening status
          </p>
        </div>
        <button
          onClick={openCreateModal}
          className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-gradient-to-r from-iris-500 to-iris-600 hover:from-iris-400 hover:to-iris-500 text-white text-sm font-semibold shadow-md self-start"
        >
          <Plus className="w-4 h-4" />
          <span>Add Patient</span>
        </button>
      </div>

      {/* Filter & Search Bar */}
      <div className="card-medical p-4 flex flex-col md:flex-row items-stretch md:items-center justify-between gap-3">
        <form onSubmit={handleSearchSubmit} className="flex flex-1 gap-2">
          <div className="relative flex-1 max-w-md">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search by patient name, ID (GB-1001), or partner..."
              className="w-full pl-9 pr-3 py-2 text-sm bg-slate-50 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-teal-500/30"
            />
          </div>
          <button
            type="submit"
            className="px-4 py-2 rounded-xl bg-navy-900 text-white text-sm font-medium hover:bg-navy-800"
          >
            Search
          </button>
        </form>

        <div className="flex items-center gap-2">
          <span className="text-xs font-semibold text-slate-500">Status:</span>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="px-3 py-2 text-sm bg-slate-50 border border-slate-200 rounded-xl"
          >
            <option value="All">All</option>
            <option value="Completed">Completed</option>
            <option value="Requires Review">Requires Review</option>
            <option value="Pending Testing">Pending Testing</option>
          </select>
        </div>
      </div>

      {/* Table */}
      <div className="card-medical overflow-hidden">
        {loading ? (
          <div className="p-8 text-center text-sm text-slate-500">Loading patients...</div>
        ) : (
          <PatientTable
            patients={patients}
            onEdit={openEditModal}
            onDelete={(p) => setDeleteTarget(p)}
          />
        )}
      </div>

      {/* Add / Edit Modal */}
      {modalOpen && (
        <div className="fixed inset-0 z-50 bg-obsidian-950/75 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-white dark:bg-obsidian-800 border border-slate-200 dark:border-wisteria-400/25 rounded-3xl shadow-2xl w-full max-w-3xl max-h-[90vh] overflow-y-auto p-6">
            <div className="flex items-center justify-between pb-4 border-b border-slate-200 dark:border-wisteria-400/15">
              <div>
                <h2 className="text-lg font-bold text-slate-900 dark:text-white">
                  {editingPatient ? `Edit Patient (${editingPatient.patient_code})` : 'Register New Patient'}
                </h2>
                <p className="text-xs text-slate-500">Synthetic demonstration data only — no real PHI</p>
              </div>
              <button
                onClick={() => setModalOpen(false)}
                className="p-2 rounded-lg text-slate-400 hover:bg-slate-100"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {formError && (
              <div className="mt-4 p-3 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-xs flex items-center gap-2">
                <AlertCircle className="w-4 h-4 shrink-0" />
                <span>{formError}</span>
              </div>
            )}

            <form onSubmit={handleSave} className="mt-5 space-y-6">
              {/* Patient Information */}
              <div>
                <h3 className="text-xs font-bold uppercase tracking-wider text-teal-700 mb-3">
                  1. Patient Information
                </h3>
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">
                      Patient ID (auto if blank)
                    </label>
                    <input
                      disabled={Boolean(editingPatient)}
                      value={form.patient_code}
                      onChange={(e) => setForm({ ...form, patient_code: e.target.value })}
                      placeholder="GB-1006"
                      className="w-full px-3 py-2 text-sm border border-slate-200 rounded-xl disabled:bg-slate-100"
                    />
                  </div>
                  <div className="sm:col-span-2">
                    <label className="block text-xs font-semibold text-slate-700 mb-1">
                      Full Name *
                    </label>
                    <input
                      required
                      value={form.full_name}
                      onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                      className="w-full px-3 py-2 text-sm border border-slate-200 rounded-xl"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">Age *</label>
                    <input
                      type="number"
                      min={0}
                      max={120}
                      required
                      value={form.age}
                      onChange={(e) => setForm({ ...form, age: e.target.value })}
                      className="w-full px-3 py-2 text-sm border border-slate-200 rounded-xl"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">Gender *</label>
                    <select
                      value={form.gender}
                      onChange={(e) => setForm({ ...form, gender: e.target.value })}
                      className="w-full px-3 py-2 text-sm border border-slate-200 rounded-xl"
                    >
                      <option>Female</option>
                      <option>Male</option>
                      <option>Other</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">
                      Synthetic Phone
                    </label>
                    <input
                      value={form.contact_phone}
                      onChange={(e) => setForm({ ...form, contact_phone: e.target.value })}
                      placeholder="+1-555-0199"
                      className="w-full px-3 py-2 text-sm border border-slate-200 rounded-xl"
                    />
                  </div>
                </div>
              </div>

              {/* Partner Information */}
              <div>
                <h3 className="text-xs font-bold uppercase tracking-wider text-sky-700 mb-3">
                  2. Partner Information
                </h3>
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">
                      Partner Name
                    </label>
                    <input
                      value={form.partner_name}
                      onChange={(e) => setForm({ ...form, partner_name: e.target.value })}
                      className="w-full px-3 py-2 text-sm border border-slate-200 rounded-xl"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">
                      Partner Age
                    </label>
                    <input
                      type="number"
                      min={0}
                      max={120}
                      value={form.partner_age}
                      onChange={(e) => setForm({ ...form, partner_age: e.target.value })}
                      className="w-full px-3 py-2 text-sm border border-slate-200 rounded-xl"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">
                      Partner Gender
                    </label>
                    <select
                      value={form.partner_gender}
                      onChange={(e) => setForm({ ...form, partner_gender: e.target.value })}
                      className="w-full px-3 py-2 text-sm border border-slate-200 rounded-xl"
                    >
                      <option>Male</option>
                      <option>Female</option>
                      <option>Other</option>
                    </select>
                  </div>
                  <div className="sm:col-span-3">
                    <label className="block text-xs font-semibold text-slate-700 mb-1">
                      Partner Relevant Medical History
                    </label>
                    <textarea
                      rows={2}
                      value={form.partner_medical_history}
                      onChange={(e) =>
                        setForm({ ...form, partner_medical_history: e.target.value })
                      }
                      className="w-full px-3 py-2 text-sm border border-slate-200 rounded-xl"
                    />
                  </div>
                </div>
              </div>

              {/* Genetic Information */}
              <div>
                <h3 className="text-xs font-bold uppercase tracking-wider text-indigo-700 mb-3">
                  3. Genetic Information
                </h3>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">
                      Primary Condition Evaluated
                    </label>
                    <select
                      value={form.primary_condition_interest}
                      onChange={(e) =>
                        setForm({ ...form, primary_condition_interest: e.target.value })
                      }
                      className="w-full px-3 py-2 text-sm border border-slate-200 rounded-xl"
                    >
                      <option value="beta_thalassemia">Beta-Thalassemia (Autosomal Recessive)</option>
                      <option value="sickle_cell">Sickle Cell Disease (Autosomal Recessive)</option>
                      <option value="cystic_fibrosis">Cystic Fibrosis (Autosomal Recessive)</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">
                      Assessment Status
                    </label>
                    <select
                      value={form.assessment_status}
                      onChange={(e) => setForm({ ...form, assessment_status: e.target.value })}
                      className="w-full px-3 py-2 text-sm border border-slate-200 rounded-xl"
                    >
                      <option>Requires Review</option>
                      <option>Pending Testing</option>
                      <option>Completed</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">
                      Patient Carrier Status
                    </label>
                    <select
                      value={form.carrier_status}
                      onChange={(e) => setForm({ ...form, carrier_status: e.target.value })}
                      className="w-full px-3 py-2 text-sm border border-slate-200 rounded-xl"
                    >
                      <option value="unknown">Unknown</option>
                      <option value="carrier">Confirmed Carrier (Aa)</option>
                      <option value="affected">Affected (aa)</option>
                      <option value="non_carrier">Not Affected &amp; Not a Carrier (AA)</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">
                      Partner Carrier Status
                    </label>
                    <select
                      value={form.partner_carrier_status}
                      onChange={(e) =>
                        setForm({ ...form, partner_carrier_status: e.target.value })
                      }
                      className="w-full px-3 py-2 text-sm border border-slate-200 rounded-xl"
                    >
                      <option value="unknown">Unknown</option>
                      <option value="carrier">Confirmed Carrier (Aa)</option>
                      <option value="affected">Affected (aa)</option>
                      <option value="non_carrier">Not Affected &amp; Not a Carrier (AA)</option>
                    </select>
                  </div>
                  <div className="sm:col-span-2">
                    <label className="block text-xs font-semibold text-slate-700 mb-1">
                      Known Genetic Conditions &amp; Test Results
                    </label>
                    <input
                      value={form.known_genetic_conditions}
                      onChange={(e) =>
                        setForm({ ...form, known_genetic_conditions: e.target.value })
                      }
                      className="w-full px-3 py-2 text-sm border border-slate-200 rounded-xl mb-2"
                    />
                    <textarea
                      rows={2}
                      placeholder="Genetic test results summary..."
                      value={form.genetic_test_results}
                      onChange={(e) => setForm({ ...form, genetic_test_results: e.target.value })}
                      className="w-full px-3 py-2 text-sm border border-slate-200 rounded-xl"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">
                      Unknown Genetic Status Notes
                    </label>
                    <input
                      value={form.unknown_genetic_status}
                      onChange={(e) =>
                        setForm({ ...form, unknown_genetic_status: e.target.value })
                      }
                      placeholder="Specify any missing test results..."
                      className="w-full px-3 py-2 text-sm border border-slate-200 rounded-xl"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">
                      Family History Summary
                    </label>
                    <input
                      value={form.family_history}
                      onChange={(e) => setForm({ ...form, family_history: e.target.value })}
                      className="w-full px-3 py-2 text-sm border border-slate-200 rounded-xl"
                    />
                  </div>
                </div>
              </div>

              <div className="flex justify-end gap-3 pt-4 border-t border-slate-200">
                <button
                  type="button"
                  onClick={() => setModalOpen(false)}
                  className="px-4 py-2 rounded-xl border border-slate-200 text-sm font-medium text-slate-600 hover:bg-slate-50"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={saving}
                  className="px-5 py-2 rounded-xl bg-teal-600 hover:bg-teal-700 text-white text-sm font-semibold"
                >
                  {saving ? 'Saving...' : editingPatient ? 'Save Changes' : 'Create Patient'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Delete Confirmation Modal */}
      {deleteTarget && (
        <div className="fixed inset-0 z-50 bg-slate-900/60 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl shadow-xl max-w-md w-full p-6">
            <h3 className="text-lg font-bold text-slate-900">Confirm Patient Deletion</h3>
            <p className="mt-2 text-sm text-slate-600">
              Are you sure you want to delete <strong>{deleteTarget.full_name}</strong> (
              {deleteTarget.patient_code})? This will also delete their family tree and saved
              assessments.
            </p>
            <div className="mt-5 flex justify-end gap-3">
              <button
                onClick={() => setDeleteTarget(null)}
                className="px-4 py-2 rounded-xl border border-slate-200 text-sm font-medium text-slate-600"
              >
                Cancel
              </button>
              <button
                onClick={confirmDelete}
                className="px-4 py-2 rounded-xl bg-rose-600 hover:bg-rose-700 text-white text-sm font-semibold"
              >
                Delete Record
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
