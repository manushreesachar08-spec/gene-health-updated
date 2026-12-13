import React, { useEffect, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import {
  AlertCircle,
  Dna,
  KeyRound,
  Lock,
  Mail,
  Sparkles,
  Stethoscope,
  UserCheck,
} from 'lucide-react';
import { DNAHelix3D, MolecularBackdrop } from '../components/GenomicVisuals';
import { ThemeToggle } from '../context/ThemeContext';
import { authAPI, patientPortalAPI } from '../services/api';

export default function Login() {
  const [searchParams] = useSearchParams();
  const [portalRole, setPortalRole] = useState(
    searchParams.get('role') === 'patient' ? 'patient' : 'doctor'
  );
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [demoEnabled, setDemoEnabled] = useState(true);

  const [showForgot, setShowForgot] = useState(false);
  const [forgotEmail, setForgotEmail] = useState('');
  const [forgotMessage, setForgotMessage] = useState('');

  const navigate = useNavigate();

  useEffect(() => {
    authAPI
      .config()
      .then((res) => setDemoEnabled(Boolean(res.data?.demo_auth_enabled)))
      .catch(() => {});
  }, []);

  const performLogin = async (loginEmail, loginPassword, role = portalRole) => {
    setError('');
    setLoading(true);
    try {
      if (role === 'patient') {
        const res = await patientPortalAPI.login({ email: loginEmail, password: loginPassword });
        localStorage.setItem('genebridge_token', res.data.access_token);
        localStorage.setItem('genebridge_role', 'patient');
        localStorage.setItem('genebridge_patient_account', JSON.stringify(res.data.account));
        localStorage.removeItem('genebridge_doctor');
        navigate('/patient-portal');
      } else {
        const res = await authAPI.login({ email: loginEmail, password: loginPassword });
        localStorage.setItem('genebridge_token', res.data.access_token);
        localStorage.setItem('genebridge_role', 'doctor');
        localStorage.setItem('genebridge_doctor', JSON.stringify(res.data.doctor));
        localStorage.removeItem('genebridge_patient_account');
        navigate('/');
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'Login failed. Please verify your credentials.');
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    performLogin(email, password, portalRole);
  };

  const handleDemoLogin = () => {
    if (portalRole === 'patient') {
      setEmail('priya.nair@patient.demo');
      setPassword('PatientDemo2026!');
      performLogin('priya.nair@patient.demo', 'PatientDemo2026!', 'patient');
    } else {
      setEmail('dr.sharma@genebridge.demo');
      setPassword('GeneBridge2026!');
      performLogin('dr.sharma@genebridge.demo', 'GeneBridge2026!', 'doctor');
    }
  };

  const handleForgotSubmit = async (e) => {
    e.preventDefault();
    try {
      const res = await authAPI.forgotPassword(forgotEmail || email);
      setForgotMessage(res.data.message);
    } catch {
      setForgotMessage('Unable to reach backend service.');
    }
  };

  return (
    <div className="min-h-screen bg-[#F7F6FC] dark:bg-obsidian-900 flex items-center justify-center p-4 relative overflow-hidden transition-colors">
      <MolecularBackdrop />
      <div className="absolute top-4 right-4 z-20">
        <ThemeToggle />
      </div>

      <div className="relative z-10 w-full max-w-5xl grid md:grid-cols-2 bg-white/90 dark:bg-obsidian-800/85 backdrop-blur-xl border border-slate-200 dark:border-wisteria-400/25 rounded-3xl shadow-2xl overflow-hidden animate-page-enter">
        {/* Left Clinical 3D DNA Panel */}
        <div className="bg-gradient-to-br from-obsidian-900 via-obsidian-800 to-obsidian-950 text-white p-8 flex flex-col justify-between relative overflow-hidden">
          <div>
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-xl bg-iris-500/25 border border-iris-400/40 flex items-center justify-center text-jade-400">
                  <Dna className="w-6 h-6" />
                </div>
                <div>
                  <h1 className="text-xl font-bold tracking-tight">GenHealth</h1>
                  <p className="text-xs text-wisteria-300">Ancestral Genetic Risk &amp; CDS</p>
                </div>
              </div>
              <Link to="/welcome" className="text-xs text-jade-400 hover:underline font-medium">
                Platform Overview →
              </Link>
            </div>

            <div className="my-4 flex justify-center scale-75 -my-6">
              <DNAHelix3D />
            </div>

            <h2 className="text-xl font-bold leading-snug">
              AI-Powered Pre-Conception &amp; Ancestral Genetic Decision Support
            </h2>
            <p className="mt-2 text-xs text-slate-300 leading-relaxed">
              Dual-portal platform with validated AR/AD/X-Linked Mendelian engines, interactive
              React Flow pedigrees, Live Gemini + ChromaDB RAG, and consent-controlled access.
            </p>
          </div>

          {demoEnabled ? (
            <div className="mt-6 rounded-2xl bg-obsidian-900/90 border border-champagne-400/30 p-4 space-y-1.5">
              <p className="text-xs font-bold uppercase tracking-wider text-champagne-400">
                {portalRole === 'patient'
                  ? 'Seeded Demo Patient Account'
                  : 'Seeded Demo Doctor Account'}
              </p>
              {portalRole === 'patient' ? (
                <>
                  <p className="text-xs text-slate-200">
                    Email: <span className="font-mono text-jade-400">priya.nair@patient.demo</span>
                  </p>
                  <p className="text-xs text-slate-200">
                    Password: <span className="font-mono text-jade-400">PatientDemo2026!</span>
                  </p>
                </>
              ) : (
                <>
                  <p className="text-xs text-slate-200">
                    Email: <span className="font-mono text-jade-400">dr.sharma@genebridge.demo</span>
                  </p>
                  <p className="text-xs text-slate-200">
                    Password: <span className="font-mono text-jade-400">GeneBridge2026!</span>
                  </p>
                </>
              )}
              <p className="text-[11px] text-slate-400 pt-1">
                Synthetic academic prototype only. Do not enter real patient identifiers.
              </p>
            </div>
          ) : (
            <div className="mt-6 rounded-2xl bg-obsidian-900/90 border border-wisteria-400/25 p-4 text-xs text-slate-300">
              Production mode active: demo credentials are disabled. Please sign in with your
              registered account.
            </div>
          )}
        </div>

        {/* Right Form Panel */}
        <div className="p-8 flex flex-col justify-center">
          {!showForgot ? (
            <>
              <div className="grid grid-cols-2 gap-2 p-1 rounded-xl bg-slate-100 dark:bg-obsidian-900 mb-5 border border-slate-200 dark:border-wisteria-400/20">
                <button
                  type="button"
                  onClick={() => {
                    setPortalRole('doctor');
                    setError('');
                  }}
                  className={`py-2 px-3 rounded-lg text-xs font-semibold flex items-center justify-center gap-1.5 transition-all ${
                    portalRole === 'doctor'
                      ? 'bg-gradient-to-r from-iris-500 to-iris-600 text-white shadow-sm'
                      : 'text-slate-600 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white'
                  }`}
                >
                  <Stethoscope className="w-3.5 h-3.5" />
                  <span>Doctor Portal</span>
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setPortalRole('patient');
                    setError('');
                  }}
                  className={`py-2 px-3 rounded-lg text-xs font-semibold flex items-center justify-center gap-1.5 transition-all ${
                    portalRole === 'patient'
                      ? 'bg-gradient-to-r from-jade-500 to-jade-600 text-white shadow-sm'
                      : 'text-slate-600 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white'
                  }`}
                >
                  <UserCheck className="w-3.5 h-3.5" />
                  <span>Patient Portal</span>
                </button>
              </div>

              <h3 className="text-xl font-bold text-slate-900 dark:text-white">
                {portalRole === 'patient' ? 'Patient Sign In' : 'Doctor Sign In'}
              </h3>
              <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
                {portalRole === 'patient'
                  ? 'View your pedigree, consent settings, and clinician-reviewed results.'
                  : 'Access the clinician portal to review consented patient assessments.'}
              </p>

              {error && (
                <div className="mt-4 p-3 rounded-xl bg-rose-500/10 border border-rose-400/40 text-rose-700 dark:text-rose-300 text-xs flex items-center gap-2">
                  <AlertCircle className="w-4 h-4 shrink-0" />
                  <span>{error}</span>
                </div>
              )}

              {demoEnabled && (
                <button
                  type="button"
                  onClick={handleDemoLogin}
                  disabled={loading}
                  className="mt-5 w-full py-2.5 px-4 rounded-xl bg-jade-500/15 hover:bg-jade-500/25 text-jade-800 dark:text-jade-300 border border-jade-400/35 text-sm font-semibold flex items-center justify-center gap-2 transition-colors"
                >
                  <Sparkles className="w-4 h-4 text-jade-600 dark:text-jade-400" />
                  <span>
                    {portalRole === 'patient'
                      ? 'One-Click Demo Patient Login'
                      : 'One-Click Demo Doctor Login'}
                  </span>
                </button>
              )}

              <div className="my-5 flex items-center gap-3 text-xs text-slate-400">
                <div className="flex-1 h-px bg-slate-200 dark:bg-wisteria-400/20" />
                <span>or sign in with email</span>
                <div className="flex-1 h-px bg-slate-200 dark:bg-wisteria-400/20" />
              </div>

              <form onSubmit={handleSubmit} className="space-y-4">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                    Email
                  </label>
                  <div className="relative">
                    <Mail className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
                    <input
                      type="email"
                      required
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                      placeholder={
                        portalRole === 'patient'
                          ? 'priya.nair@patient.demo'
                          : 'dr.sharma@genebridge.demo'
                      }
                      className="w-full pl-9 pr-3 py-2.5 text-sm border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-iris-500/40"
                    />
                  </div>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                    Password
                  </label>
                  <div className="relative">
                    <Lock className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
                    <input
                      type="password"
                      required
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      placeholder="••••••••"
                      className="w-full pl-9 pr-3 py-2.5 text-sm border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-iris-500/40"
                    />
                  </div>
                </div>

                <div className="flex items-center justify-between text-xs">
                  <button
                    type="button"
                    onClick={() => {
                      setForgotMessage('');
                      setShowForgot(true);
                    }}
                    className="text-iris-600 dark:text-wisteria-300 hover:underline font-medium"
                  >
                    Forgot password?
                  </button>
                  <Link
                    to={`/register?role=${portalRole}`}
                    className="text-jade-600 dark:text-jade-400 hover:underline font-medium"
                  >
                    Register {portalRole} account
                  </Link>
                </div>

                <button
                  type="submit"
                  disabled={loading}
                  className="w-full py-2.5 rounded-xl bg-gradient-to-r from-iris-500 to-iris-600 hover:from-iris-400 hover:to-iris-500 text-white text-sm font-semibold shadow-md transition-all disabled:opacity-60"
                >
                  {loading ? 'Signing in...' : 'Sign In'}
                </button>
              </form>
            </>
          ) : (
            <div>
              <h3 className="text-xl font-bold text-slate-900 dark:text-white flex items-center gap-2">
                <KeyRound className="w-5 h-5 text-iris-500" /> Reset Password (MVP)
              </h3>
              <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
                Enter your account email to inspect the academic prototype reset policy.
              </p>
              <form onSubmit={handleForgotSubmit} className="mt-5 space-y-4">
                <input
                  type="email"
                  required
                  value={forgotEmail}
                  onChange={(e) => setForgotEmail(e.target.value)}
                  placeholder="Enter account email"
                  className="w-full px-3.5 py-2.5 text-sm border border-slate-200 rounded-xl"
                />
                {forgotMessage && (
                  <div className="p-3 rounded-xl bg-iris-500/10 border border-iris-400/30 text-xs text-iris-800 dark:text-wisteria-200">
                    {forgotMessage}
                  </div>
                )}
                <div className="flex gap-2">
                  <button
                    type="submit"
                    className="flex-1 py-2.5 rounded-xl bg-iris-500 hover:bg-iris-600 text-white text-sm font-semibold"
                  >
                    Request Reset
                  </button>
                  <button
                    type="button"
                    onClick={() => setShowForgot(false)}
                    className="px-4 py-2.5 rounded-xl border border-slate-200 dark:border-wisteria-400/25 text-sm font-medium text-slate-600 dark:text-slate-300"
                  >
                    Back
                  </button>
                </div>
              </form>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
