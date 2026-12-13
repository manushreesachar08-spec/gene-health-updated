import React from 'react';

const STATUS_STYLES = {
  Completed:
    'bg-jade-500/15 text-jade-700 dark:text-jade-300 border-jade-400/35',
  'Requires Review':
    'bg-champagne-500/15 text-amber-800 dark:text-champagne-300 border-champagne-400/35',
  'Pending Testing':
    'bg-iris-500/15 text-iris-700 dark:text-wisteria-300 border-iris-400/35',
  'Future Model (Not Calculated)':
    'bg-slate-200/70 dark:bg-obsidian-700 text-slate-700 dark:text-slate-300 border-slate-300 dark:border-slate-600',
  affected:
    'bg-red-500/15 text-red-700 dark:text-red-300 border-red-400/40',
  confirmed_carrier:
    'bg-champagne-500/15 text-amber-800 dark:text-champagne-300 border-champagne-400/40',
  no_known_condition:
    'bg-jade-500/15 text-jade-700 dark:text-jade-300 border-jade-400/40',
  unknown:
    'bg-slate-200/70 dark:bg-obsidian-700 text-slate-700 dark:text-slate-300 border-slate-300 dark:border-slate-600',
};

const LABELS = {
  affected: 'Affected',
  confirmed_carrier: 'Confirmed Carrier',
  no_known_condition: 'No Known Condition',
  unknown: 'Unknown Status',
};

export default function StatusBadge({ status }) {
  const style =
    STATUS_STYLES[status] ||
    'bg-slate-100 dark:bg-obsidian-700 text-slate-700 dark:text-slate-300 border-slate-200 dark:border-slate-600';
  const label = LABELS[status] || status || 'Unknown';
  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold border ${style}`}
    >
      {label}
    </span>
  );
}
