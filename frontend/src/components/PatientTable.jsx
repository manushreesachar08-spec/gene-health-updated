import React from 'react';
import { Link } from 'react-router-dom';
import { Eye, Pencil, Trash2 } from 'lucide-react';
import StatusBadge from './StatusBadge';

export default function PatientTable({
  patients = [],
  onEdit,
  onDelete,
  compact = false,
}) {
  if (!patients.length) {
    return (
      <div className="text-center py-10 text-sm text-slate-500 dark:text-slate-400">
        No patient records match your current criteria.
      </div>
    );
  }

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-left border-collapse">
        <thead>
          <tr className="border-b border-slate-200 dark:border-wisteria-400/15 text-[11px] font-semibold uppercase tracking-wider text-slate-500 dark:text-wisteria-300 bg-slate-50/70 dark:bg-obsidian-900/60">
            <th className="py-3 px-4">Patient ID</th>
            <th className="py-3 px-4">Patient Name</th>
            <th className="py-3 px-4">Age</th>
            <th className="py-3 px-4">Gender</th>
            <th className="py-3 px-4">Partner Name</th>
            <th className="py-3 px-4">Assessment Status</th>
            <th className="py-3 px-4 text-right">Actions</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-100 dark:divide-wisteria-400/10 text-sm">
          {patients.map((patient) => (
            <tr
              key={patient.id}
              className="hover:bg-slate-50/80 dark:hover:bg-obsidian-700/50 transition-colors"
            >
              <td className="py-3.5 px-4 font-mono text-xs font-semibold text-iris-600 dark:text-jade-400">
                {patient.patient_code}
              </td>
              <td className="py-3.5 px-4 font-medium text-slate-900 dark:text-white">
                {patient.full_name}
              </td>
              <td className="py-3.5 px-4 text-slate-600 dark:text-slate-300">{patient.age}</td>
              <td className="py-3.5 px-4 text-slate-600 dark:text-slate-300">{patient.gender}</td>
              <td className="py-3.5 px-4 text-slate-600 dark:text-slate-300">
                {patient.partner_name || '—'}
              </td>
              <td className="py-3.5 px-4">
                <StatusBadge status={patient.assessment_status} />
              </td>
              <td className="py-3.5 px-4 text-right">
                <div className="inline-flex items-center gap-2">
                  <Link
                    to={`/patients/${patient.id}`}
                    className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs font-medium text-iris-700 dark:text-wisteria-200 bg-iris-500/10 hover:bg-iris-500/20 border border-iris-400/30 transition-colors"
                  >
                    <Eye className="w-3.5 h-3.5" />
                    <span>View Details</span>
                  </Link>
                  {!compact && onEdit && (
                    <button
                      onClick={() => onEdit(patient)}
                      className="p-1.5 rounded-lg text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-obsidian-700 border border-slate-200 dark:border-wisteria-400/20"
                      title="Edit patient"
                    >
                      <Pencil className="w-3.5 h-3.5" />
                    </button>
                  )}
                  {!compact && onDelete && (
                    <button
                      onClick={() => onDelete(patient)}
                      className="p-1.5 rounded-lg text-rose-600 dark:text-rose-400 hover:bg-rose-500/10 border border-rose-300 dark:border-rose-400/30"
                      title="Delete patient"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  )}
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
