import React, { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { AlertCircle, Info, Plus, X } from 'lucide-react';
import FamilyTree from '../components/FamilyTree';
import { familyAPI, patientsAPI } from '../services/api';

const EMPTY_MEMBER = {
  name: '',
  relationship_type: 'Maternal Grandmother',
  lineage: 'maternal',
  generation: 1,
  known_condition: 'None reported',
  genetic_status: 'unknown',
  notes: '',
};

export default function FamilyTreePage() {
  const [searchParams] = useSearchParams();
  const [patients, setPatients] = useState([]);
  const [selectedPatientId, setSelectedPatientId] = useState('');
  const [members, setMembers] = useState([]);
  const [loading, setLoading] = useState(true);

  const [modalOpen, setModalOpen] = useState(false);
  const [editingMember, setEditingMember] = useState(null);
  const [form, setForm] = useState(EMPTY_MEMBER);

  useEffect(() => {
    patientsAPI.list().then((res) => {
      const list = res.data || [];
      setPatients(list);
      const paramId = searchParams.get('patient');
      if (paramId && list.some((p) => String(p.id) === paramId)) {
        setSelectedPatientId(paramId);
      } else if (list.length > 0) {
        setSelectedPatientId(String(list[0].id));
      }
      setLoading(false);
    });
  }, []);

  const loadFamily = async (pid) => {
    if (!pid) return;
    const res = await familyAPI.list(pid);
    setMembers(res.data || []);
  };

  useEffect(() => {
    if (selectedPatientId) {
      loadFamily(selectedPatientId);
    }
  }, [selectedPatientId]);

  const openAddModal = () => {
    setEditingMember(null);
    setForm(EMPTY_MEMBER);
    setModalOpen(true);
  };

  const openEditModal = (member) => {
    setEditingMember(member);
    setForm({
      name: member.name,
      relationship_type: member.relationship_type,
      lineage: member.lineage,
      generation: member.generation,
      known_condition: member.known_condition || '',
      genetic_status: member.genetic_status,
      notes: member.notes || '',
    });
    setModalOpen(true);
  };

  const handleSave = async (e) => {
    e.preventDefault();
    const payload = { ...form, generation: Number(form.generation) };
    if (editingMember) {
      await familyAPI.update(selectedPatientId, editingMember.id, payload);
    } else {
      await familyAPI.create(selectedPatientId, payload);
    }
    setModalOpen(false);
    await loadFamily(selectedPatientId);
  };

  const handleDelete = async (member) => {
    if (!window.confirm(`Remove ${member.name} (${member.relationship_type}) from this tree?`)) {
      return;
    }
    await familyAPI.remove(selectedPatientId, member.id);
    await loadFamily(selectedPatientId);
  };

  const selectedPatient = patients.find((p) => String(p.id) === selectedPatientId);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">
            Ancestral Family Genetic Tree
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-0.5">
            Interactive three-generation maternal and paternal pedigree visualization
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <select
            value={selectedPatientId}
            onChange={(e) => setSelectedPatientId(e.target.value)}
            className="px-3.5 py-2 text-sm bg-white dark:bg-obsidian-800 border border-slate-200 dark:border-wisteria-400/25 rounded-xl font-medium text-slate-800 dark:text-white"
          >
            {patients.map((p) => (
              <option key={p.id} value={p.id}>
                {p.patient_code} — {p.full_name} &amp; {p.partner_name || 'No Partner'}
              </option>
            ))}
          </select>

          <button
            onClick={openAddModal}
            disabled={!selectedPatientId}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-gradient-to-r from-iris-500 to-iris-600 hover:from-iris-400 hover:to-iris-500 text-white text-sm font-semibold shadow-md"
          >
            <Plus className="w-4 h-4" />
            <span>Add Family Member</span>
          </button>
        </div>
      </div>

      {/* Clinical Guardrail Banner */}
      <div className="rounded-2xl bg-champagne-500/10 border border-champagne-400/35 p-4 flex items-start gap-3 text-xs text-amber-900 dark:text-champagne-300">
        <Info className="w-4 h-4 text-champagne-500 shrink-0 mt-0.5" />
        <div>
          <strong>Clinical Interpretation Rule:</strong> Family medical history visualizes reported
          ancestral context across maternal and paternal lineages, but{' '}
          <strong>never infers or proves carrier status</strong>. Confirmed laboratory testing of
          both biological partners is required for risk calculation.
        </div>
      </div>

      <div className="card-medical p-6">
        {loading ? (
          <p className="text-sm text-slate-500">Loading pedigree...</p>
        ) : !selectedPatient ? (
          <div className="text-center py-8 text-sm text-slate-500 flex items-center justify-center gap-2">
            <AlertCircle className="w-4 h-4" /> Please register a patient first.
          </div>
        ) : (
          <FamilyTree
            members={members}
            onEditMember={openEditModal}
            onDeleteMember={handleDelete}
          />
        )}
      </div>

      {/* Add/Edit Family Member Modal */}
      {modalOpen && (
        <div className="fixed inset-0 z-50 bg-slate-900/60 flex items-center justify-center p-4">
          <div className="bg-white rounded-3xl shadow-2xl w-full max-w-lg p-6">
            <div className="flex items-center justify-between pb-3 border-b border-slate-200">
              <h2 className="text-lg font-bold text-slate-900">
                {editingMember ? 'Edit Family Member' : 'Add Family Member'}
              </h2>
              <button
                onClick={() => setModalOpen(false)}
                className="p-1.5 rounded-lg text-slate-400 hover:bg-slate-100"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleSave} className="mt-4 space-y-4">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Full Name *
                </label>
                <input
                  required
                  value={form.name}
                  onChange={(e) => setForm({ ...form, name: e.target.value })}
                  className="w-full px-3 py-2 text-sm border border-slate-200 rounded-xl"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Relationship *
                  </label>
                  <input
                    required
                    value={form.relationship_type}
                    onChange={(e) => setForm({ ...form, relationship_type: e.target.value })}
                    placeholder="e.g. Maternal Grandmother"
                    className="w-full px-3 py-2 text-sm border border-slate-200 rounded-xl"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Lineage *
                  </label>
                  <select
                    value={form.lineage}
                    onChange={(e) => setForm({ ...form, lineage: e.target.value })}
                    className="w-full px-3 py-2 text-sm border border-slate-200 rounded-xl"
                  >
                    <option value="maternal">Maternal</option>
                    <option value="paternal">Paternal</option>
                    <option value="patient">Patient</option>
                    <option value="partner">Partner</option>
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Generation *
                  </label>
                  <select
                    value={form.generation}
                    onChange={(e) => setForm({ ...form, generation: Number(e.target.value) })}
                    className="w-full px-3 py-2 text-sm border border-slate-200 rounded-xl"
                  >
                    <option value={1}>Generation 1 (Grandparents)</option>
                    <option value={2}>Generation 2 (Parents)</option>
                    <option value={3}>Generation 3 (Patient / Partner)</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Genetic Status *
                  </label>
                  <select
                    value={form.genetic_status}
                    onChange={(e) => setForm({ ...form, genetic_status: e.target.value })}
                    className="w-full px-3 py-2 text-sm border border-slate-200 rounded-xl"
                  >
                    <option value="unknown">Unknown Status (Grey)</option>
                    <option value="no_known_condition">No Known Condition (Green)</option>
                    <option value="confirmed_carrier">Confirmed Carrier (Orange)</option>
                    <option value="affected">Affected (Red)</option>
                  </select>
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Known Hereditary Condition
                </label>
                <input
                  value={form.known_condition}
                  onChange={(e) => setForm({ ...form, known_condition: e.target.value })}
                  className="w-full px-3 py-2 text-sm border border-slate-200 rounded-xl"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Notes</label>
                <textarea
                  rows={2}
                  value={form.notes}
                  onChange={(e) => setForm({ ...form, notes: e.target.value })}
                  className="w-full px-3 py-2 text-sm border border-slate-200 rounded-xl"
                />
              </div>

              <div className="flex justify-end gap-2 pt-3 border-t border-slate-200">
                <button
                  type="button"
                  onClick={() => setModalOpen(false)}
                  className="px-4 py-2 rounded-xl border border-slate-200 text-sm text-slate-600"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-5 py-2 rounded-xl bg-teal-600 hover:bg-teal-700 text-white text-sm font-semibold"
                >
                  Save Member
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
