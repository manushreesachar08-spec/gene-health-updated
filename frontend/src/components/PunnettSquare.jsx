import React from 'react';

const getCellStyle = (genotype = '', phenotype = '') => {
  const p = phenotype.toLowerCase();
  if (p.includes('affected')) {
    return 'bg-rose-500/10 border-rose-400/40 text-rose-900 dark:text-rose-200';
  }
  if (p.includes('carrier')) {
    return 'bg-champagne-500/15 border-champagne-400/40 text-amber-900 dark:text-champagne-300';
  }
  if (p.includes('unaffected')) {
    return 'bg-jade-500/15 border-jade-400/40 text-emerald-900 dark:text-jade-300';
  }
  if (genotype === 'aa' || genotype === 'DD' || genotype === 'Dd') {
    return 'bg-rose-500/10 border-rose-400/40 text-rose-900 dark:text-rose-200';
  }
  if (genotype === 'Aa') {
    return 'bg-champagne-500/15 border-champagne-400/40 text-amber-900 dark:text-champagne-300';
  }
  return 'bg-jade-500/15 border-jade-400/40 text-emerald-900 dark:text-jade-300';
};

export default function PunnettSquare({
  punnettSquare = [],
  maternalAlleles = [],
  paternalAlleles = [],
  motherGenotype = '',
  fatherGenotype = '',
}) {
  if (!punnettSquare || punnettSquare.length !== 2) {
    return null;
  }

  return (
    <div className="bg-slate-50 dark:bg-obsidian-900/70 rounded-2xl border border-slate-200 dark:border-wisteria-400/20 p-5">
      <div className="flex items-center justify-between mb-4">
        <h4 className="text-sm font-bold text-slate-800 dark:text-white">Visual Punnett Square</h4>
        <span className="font-mono text-xs text-slate-500 dark:text-wisteria-300">
          Mother ({motherGenotype}) × Father ({fatherGenotype})
        </span>
      </div>

      <div className="grid grid-cols-3 gap-2.5 max-w-xl mx-auto">
        <div className="flex items-center justify-center rounded-xl bg-obsidian-900 border border-wisteria-400/30 text-white text-xs font-semibold p-3 text-center">
          Mother \ Father
        </div>
        {paternalAlleles.map((allele, idx) => (
          <div
            key={`p-${idx}`}
            className="flex flex-col items-center justify-center rounded-xl bg-iris-500/15 border border-iris-400/35 text-iris-800 dark:text-wisteria-200 p-3"
          >
            <span className="text-[11px] uppercase font-semibold text-iris-600 dark:text-wisteria-300">
              Father Allele
            </span>
            <span className="font-mono text-lg font-bold">{allele}</span>
          </div>
        ))}

        {punnettSquare.map((row, rIdx) => (
          <React.Fragment key={`row-${rIdx}`}>
            <div className="flex flex-col items-center justify-center rounded-xl bg-jade-500/15 border border-jade-400/35 text-emerald-900 dark:text-jade-300 p-3">
              <span className="text-[11px] uppercase font-semibold text-jade-700 dark:text-jade-400">
                Mother Allele
              </span>
              <span className="font-mono text-lg font-bold">{maternalAlleles[rIdx]}</span>
            </div>
            {row.map((cell, cIdx) => (
              <div
                key={`cell-${rIdx}-${cIdx}`}
                className={`rounded-xl border p-3.5 text-center transition-transform hover:scale-[1.03] ${getCellStyle(
                  cell.genotype,
                  cell.phenotype
                )}`}
              >
                <div className="font-mono text-lg font-bold tracking-tight">{cell.genotype}</div>
                <div className="text-xs font-semibold mt-1">{cell.phenotype}</div>
                <div className="text-[11px] opacity-80 mt-0.5">{cell.probability_percent}%</div>
              </div>
            ))}
          </React.Fragment>
        ))}
      </div>
    </div>
  );
}
