import React from 'react';

export default function StatCard({ title, value, subtitle, icon: Icon, accent = 'teal' }) {
  const accentStyles = {
    teal: 'bg-jade-500/15 text-jade-600 dark:text-jade-400 border-jade-400/30',
    blue: 'bg-iris-500/15 text-iris-600 dark:text-iris-400 border-iris-400/30',
    amber: 'bg-champagne-500/15 text-amber-600 dark:text-champagne-400 border-champagne-400/30',
    indigo: 'bg-wisteria-400/15 text-iris-600 dark:text-wisteria-300 border-wisteria-400/30',
  };

  return (
    <div className="glass-card-3d p-5">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-wisteria-300/80">
            {title}
          </p>
          <p className="mt-2 text-3xl font-bold text-slate-900 dark:text-white">{value}</p>
          {subtitle && (
            <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">{subtitle}</p>
          )}
        </div>
        {Icon && (
          <div className={`p-3 rounded-xl border ${accentStyles[accent] || accentStyles.teal}`}>
            <Icon className="w-5 h-5" />
          </div>
        )}
      </div>
    </div>
  );
}
