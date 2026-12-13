import React from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import {
  Activity,
  Bot,
  Dna,
  FileText,
  GitFork,
  LayoutDashboard,
  LogOut,
  Settings,
  Users,
  X,
} from 'lucide-react';

const NAV_ITEMS = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/patients', label: 'Patients', icon: Users },
  { to: '/family-tree', label: 'Family Genetic Tree', icon: GitFork },
  { to: '/genetic-analysis', label: 'Genetic Risk Analysis', icon: Activity },
  { to: '/assistant', label: 'AI Assistant', icon: Bot },
  { to: '/reports', label: 'Assessment Reports', icon: FileText },
  { to: '/settings', label: 'Settings', icon: Settings },
];

export default function Sidebar({ isOpen, onClose }) {
  const navigate = useNavigate();

  const handleLogout = () => {
    localStorage.removeItem('genebridge_token');
    localStorage.removeItem('genebridge_doctor');
    localStorage.removeItem('genebridge_role');
    localStorage.removeItem('genebridge_patient_account');
    navigate('/login');
  };

  return (
    <>
      {isOpen && (
        <div
          className="fixed inset-0 z-30 bg-obsidian-950/70 backdrop-blur-sm lg:hidden"
          onClick={onClose}
        />
      )}
      <aside
        className={`fixed inset-y-0 left-0 z-40 w-64 bg-obsidian-900/95 backdrop-blur-xl text-slate-100 border-r border-wisteria-400/15 flex flex-col transition-transform duration-200 lg:static lg:translate-x-0 ${
          isOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        {/* Brand Header */}
        <div className="flex items-center justify-between px-5 py-5 border-b border-wisteria-400/15">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-iris-500/30 to-jade-500/30 border border-iris-400/40 flex items-center justify-center text-jade-400 shadow-[0_0_15px_rgba(99,91,255,0.3)]">
              <Dna className="w-5 h-5" />
            </div>
            <div>
              <h1 className="text-base font-bold tracking-tight text-white">GenHealth</h1>
              <p className="text-[11px] text-wisteria-300 font-medium">Genomic Decision Support</p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="lg:hidden text-slate-400 hover:text-white"
            aria-label="Close navigation"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Navigation Links */}
        <nav className="flex-1 px-3 py-4 space-y-1.5 overflow-y-auto">
          {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              onClick={onClose}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-all ${
                  isActive
                    ? 'bg-gradient-to-r from-iris-500 to-iris-600 text-white shadow-[0_4px_18px_rgba(99,91,255,0.4)]'
                    : 'text-slate-300 hover:bg-obsidian-800 hover:text-white'
                }`
              }
            >
              <Icon className="w-4 h-4 shrink-0" />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

        {/* Academic Prototype Badge + Logout */}
        <div className="p-4 border-t border-wisteria-400/15 space-y-3">
          <div className="rounded-xl bg-obsidian-800/90 border border-champagne-400/25 p-3 text-xs text-slate-300">
            <p className="font-semibold text-champagne-400">Educational Prototype</p>
            <p className="mt-0.5 text-[11px] text-slate-400 leading-relaxed">
              Synthetic records only. Not a clinically validated diagnostic tool.
            </p>
          </div>
          <button
            onClick={handleLogout}
            className="w-full flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium text-rose-300 hover:bg-rose-500/15 hover:text-rose-200 transition-colors"
          >
            <LogOut className="w-4 h-4" />
            <span>Logout</span>
          </button>
        </div>
      </aside>
    </>
  );
}
