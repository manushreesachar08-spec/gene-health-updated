import React from 'react';

const RUNGS = Array.from({ length: 14 }, (_, i) => i);

export function DNAHelix3D({ className = '' }) {
  return (
    <div
      className={`relative flex items-center justify-center select-none pointer-events-none ${className}`}
      style={{ perspective: '900px' }}
      aria-hidden="true"
    >
      <div className="animate-dna-helix relative w-44 h-80 flex flex-col justify-between py-2">
        {RUNGS.map((i) => {
          const angle = i * 26;
          const isGold = i % 3 === 0;
          return (
            <div
              key={i}
              className="relative flex items-center justify-between h-4"
              style={{ transform: `rotateY(${angle}deg)`, transformStyle: 'preserve-3d' }}
            >
              {/* Left nucleotide */}
              <span className="w-3.5 h-3.5 rounded-full bg-gradient-to-br from-iris-400 to-iris-600 shadow-[0_0_12px_rgba(99,91,255,0.85)]" />
              {/* Hydrogen bond */}
              <span
                className={`flex-1 h-[2px] mx-1 rounded-full ${
                  isGold
                    ? 'bg-gradient-to-r from-iris-400 via-champagne-400 to-jade-400 opacity-85'
                    : 'bg-gradient-to-r from-iris-400 via-wisteria-300 to-jade-400 opacity-70'
                }`}
              />
              {/* Right nucleotide */}
              <span className="w-3.5 h-3.5 rounded-full bg-gradient-to-br from-jade-400 to-jade-600 shadow-[0_0_12px_rgba(20,216,156,0.85)]" />
            </div>
          );
        })}
      </div>
    </div>
  );
}

const PARTICLES = [
  { top: '12%', left: '8%', size: 'w-2 h-2', color: 'bg-iris-400', delay: '0s' },
  { top: '26%', left: '82%', size: 'w-2.5 h-2.5', color: 'bg-jade-400', delay: '1.2s' },
  { top: '54%', left: '16%', size: 'w-1.5 h-1.5', color: 'bg-champagne-400', delay: '2.1s' },
  { top: '72%', left: '88%', size: 'w-2 h-2', color: 'bg-wisteria-300', delay: '0.7s' },
  { top: '84%', left: '34%', size: 'w-2 h-2', color: 'bg-jade-400', delay: '1.8s' },
  { top: '18%', left: '52%', size: 'w-1.5 h-1.5', color: 'bg-wisteria-300', delay: '2.8s' },
];

export function MolecularBackdrop() {
  return (
    <div className="absolute inset-0 overflow-hidden pointer-events-none" aria-hidden="true">
      {/* Animated Ambient Gradient Orbs */}
      <div className="animate-pulse-aura absolute -top-24 -left-24 w-96 h-96 rounded-full bg-iris-500/20 blur-3xl" />
      <div
        className="animate-pulse-aura absolute -bottom-24 -right-24 w-96 h-96 rounded-full bg-jade-500/15 blur-3xl"
        style={{ animationDelay: '3s' }}
      />
      <div className="absolute top-1/3 left-1/2 -translate-x-1/2 w-80 h-80 rounded-full bg-wisteria-400/10 blur-3xl" />

      {/* Floating Molecular Particles */}
      {PARTICLES.map((p, idx) => (
        <span
          key={idx}
          className={`animate-float-particle absolute rounded-full ${p.size} ${p.color}`}
          style={{ top: p.top, left: p.left, animationDelay: p.delay }}
        />
      ))}
    </div>
  );
}
