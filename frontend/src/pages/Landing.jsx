import React from 'react';
import { Link } from 'react-router-dom';
import {
  Activity,
  Bot,
  Dna,
  FileCheck2,
  GitFork,
  ShieldCheck,
  Sparkles,
  Stethoscope,
  UserCheck,
} from 'lucide-react';
import { DNAHelix3D, MolecularBackdrop } from '../components/GenomicVisuals';
import { ThemeToggle } from '../context/ThemeContext';

export default function Landing() {
  return (
    <div className="min-h-screen bg-[#F7F6FC] dark:bg-obsidian-900 text-slate-900 dark:text-slate-100 relative overflow-hidden transition-colors duration-300">
      <MolecularBackdrop />

      {/* Top Glass Header */}
      <header className="sticky top-0 z-30 bg-white/75 dark:bg-obsidian-900/75 backdrop-blur-xl border-b border-slate-200 dark:border-wisteria-400/15">
        <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-iris-500/25 to-jade-500/25 border border-iris-400/40 flex items-center justify-center text-jade-500 dark:text-jade-400 shadow-[0_0_20px_rgba(99,91,255,0.25)]">
              <Dna className="w-5 h-5" />
            </div>
            <div>
              <span className="font-bold text-lg tracking-tight">GenHealth</span>
              <span className="ml-2.5 text-[11px] font-semibold px-2.5 py-0.5 rounded-full bg-champagne-500/15 text-amber-800 dark:text-champagne-300 border border-champagne-400/35">
                Academic Prototype
              </span>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <ThemeToggle />
            <Link
              to="/login"
              className="px-4 py-2 rounded-xl text-sm font-medium text-slate-700 dark:text-wisteria-200 hover:bg-slate-200/60 dark:hover:bg-obsidian-800 transition-colors"
            >
              Sign In
            </Link>
            <Link
              to="/register"
              className="px-4 py-2 rounded-xl text-sm font-semibold bg-gradient-to-r from-iris-500 to-iris-600 hover:from-iris-400 hover:to-iris-500 text-white shadow-[0_6px_20px_rgba(99,91,255,0.35)] transition-all"
            >
              Create Account
            </Link>
          </div>
        </div>
      </header>

      {/* Futuristic 3D Genomic Hero */}
      <section className="relative z-10 py-14 lg:py-20 px-6">
        <div className="max-w-7xl mx-auto grid lg:grid-cols-12 gap-10 items-center">
          <div className="lg:col-span-7 animate-page-enter">
            <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-iris-500/10 border border-iris-400/30 text-xs font-bold uppercase tracking-widest text-iris-600 dark:text-wisteria-300">
              <Sparkles className="w-3.5 h-3.5 text-jade-500 dark:text-jade-400" />
              <span>Pre-Conception Hereditary Risk &amp; Clinical Decision Support</span>
            </div>

            <h1 className="mt-5 text-4xl sm:text-5xl font-extrabold leading-[1.12] tracking-tight">
              Evidence-Grounded{' '}
              <span className="bg-gradient-to-r from-iris-500 via-wisteria-400 to-jade-400 bg-clip-text text-transparent">
                Ancestral Genetic Risk Assessment
              </span>
            </h1>

            <p className="mt-5 text-slate-600 dark:text-slate-300 text-base sm:text-lg leading-relaxed max-w-2xl">
              GenHealth unifies validated Mendelian inheritance models (Autosomal Recessive,
              Autosomal Dominant, and X-Linked Recessive), interactive 3-generation React Flow
              pedigrees, Live Gemini + ChromaDB medical retrieval, and consent-controlled portals.
            </p>

            <div className="mt-8 flex flex-wrap gap-4">
              <Link
                to="/login"
                className="inline-flex items-center gap-2.5 px-6 py-3.5 rounded-2xl bg-gradient-to-r from-iris-500 to-iris-600 hover:from-iris-400 hover:to-iris-500 text-white font-semibold text-sm shadow-[0_10px_28px_rgba(99,91,255,0.4)] hover:-translate-y-0.5 transition-all"
              >
                <Stethoscope className="w-4 h-4" />
                <span>Clinician Portal Login</span>
              </Link>
              <Link
                to="/login?role=patient"
                className="inline-flex items-center gap-2.5 px-6 py-3.5 rounded-2xl bg-white/80 dark:bg-obsidian-800/80 backdrop-blur-xl border border-slate-300 dark:border-wisteria-400/30 hover:border-jade-400 text-slate-900 dark:text-white font-semibold text-sm hover:-translate-y-0.5 transition-all"
              >
                <UserCheck className="w-4 h-4 text-jade-500 dark:text-jade-400" />
                <span>Patient Portal Login</span>
              </Link>
            </div>
          </div>

          {/* 3D Rotating DNA Helix Showcase */}
          <div className="lg:col-span-5 flex justify-center">
            <div className="relative glass-card-3d p-8 w-full max-w-sm flex flex-col items-center justify-center bg-gradient-to-b from-obsidian-900/95 to-obsidian-800/95 border-wisteria-400/30 text-white">
              <DNAHelix3D />
              <div className="mt-4 text-center">
                <p className="font-mono text-xs uppercase tracking-widest text-jade-400">
                  6 Disorders • 3 Inheritance Models
                </p>
                <p className="text-xs text-wisteria-200/80 mt-1">
                  HBB • CFTR • HTT • F8 • DMD
                </p>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* 4 Interactive 3D Glass Feature Cards */}
      <section className="relative z-10 max-w-7xl mx-auto px-6 pb-10">
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-5">
          {[
            {
              icon: Activity,
              title: 'Validated Mendelian Engine',
              desc: '6 hereditary conditions across AR, AD, and X-Linked models with strict Unknown guardrails.',
              accent: 'text-iris-500 dark:text-iris-400',
            },
            {
              icon: GitFork,
              title: '3-Gen Pedigree Flow',
              desc: 'Interactive React Flow maternal & paternal family trees without inferring carrier status.',
              accent: 'text-jade-500 dark:text-jade-400',
            },
            {
              icon: Bot,
              title: 'Live Gemini + ChromaDB RAG',
              desc: 'Grounded in NIH MedlinePlus Genetics citations with de-identified clinical context.',
              accent: 'text-wisteria-400',
            },
            {
              icon: ShieldCheck,
              title: 'Consent & AES-256-GCM',
              desc: 'Patient-controlled doctor access, role-based security, and immutable audit logs.',
              accent: 'text-champagne-500 dark:text-champagne-400',
            },
          ].map(({ icon: Icon, title, desc, accent }) => (
            <div key={title} className="glass-card-3d p-6">
              <div className="w-10 h-10 rounded-xl bg-slate-100 dark:bg-obsidian-900/80 border border-slate-200 dark:border-wisteria-400/20 flex items-center justify-center">
                <Icon className={`w-5 h-5 ${accent}`} />
              </div>
              <h3 className="mt-4 font-bold text-sm text-slate-900 dark:text-white">{title}</h3>
              <p className="mt-1.5 text-xs text-slate-600 dark:text-slate-300 leading-relaxed">
                {desc}
              </p>
            </div>
          ))}
        </div>
      </section>

      {/* Disclaimer Footer */}
      <section className="relative z-10 max-w-7xl mx-auto px-6 pb-12">
        <div className="rounded-2xl bg-champagne-500/10 border border-champagne-400/35 p-5 flex items-start gap-3 text-sm text-amber-900 dark:text-champagne-300 backdrop-blur-md">
          <FileCheck2 className="w-5 h-5 text-champagne-500 shrink-0 mt-0.5" />
          <div>
            <strong>Educational Decision-Support Prototype:</strong> GenHealth uses synthetic
            patient records and public-domain medical references only. It is not a clinically
            validated diagnostic system, and all outputs require qualified clinical review.
          </div>
        </div>
      </section>
    </div>
  );
}
