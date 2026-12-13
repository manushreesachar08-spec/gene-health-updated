import React, { useEffect, useState } from 'react';
import { BrowserRouter, Navigate, Outlet, Route, Routes } from 'react-router-dom';
import Sidebar from './components/Sidebar';
import Navbar from './components/Navbar';
import { MolecularBackdrop } from './components/GenomicVisuals';
import { ThemeProvider } from './context/ThemeContext';
import Landing from './pages/Landing';
import Login from './pages/Login';
import Register from './pages/Register';
import Dashboard from './pages/Dashboard';
import Patients from './pages/Patients';
import PatientDetails from './pages/PatientDetails';
import FamilyTreePage from './pages/FamilyTreePage';
import GeneticAnalysis from './pages/GeneticAnalysis';
import Assistant from './pages/Assistant';
import Reports from './pages/Reports';
import Settings from './pages/Settings';
import PatientPortal from './pages/PatientPortal';
import { authAPI } from './services/api';

function ProtectedDoctorLayout({ doctor, setDoctor }) {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const token = localStorage.getItem('genebridge_token');
  const role = localStorage.getItem('genebridge_role') || 'doctor';

  useEffect(() => {
    if (token && role === 'doctor' && !doctor) {
      authAPI
        .me()
        .then((res) => {
          setDoctor(res.data);
          localStorage.setItem('genebridge_doctor', JSON.stringify(res.data));
        })
        .catch(() => {});
    }
  }, [token, role]);

  if (!token) {
    return <Navigate to="/login" replace />;
  }
  if (role === 'patient') {
    return <Navigate to="/patient-portal" replace />;
  }

  return (
    <div className="min-h-screen flex bg-[#F7F6FC] dark:bg-obsidian-900 text-slate-900 dark:text-slate-100 relative overflow-hidden transition-colors duration-300">
      <MolecularBackdrop />
      <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} />
      <div className="flex-1 flex flex-col min-w-0 relative z-10">
        <Navbar onOpenSidebar={() => setSidebarOpen(true)} doctor={doctor} />
        <main className="flex-1 p-4 lg:p-8 max-w-7xl w-full mx-auto animate-page-enter">
          <Outlet />
        </main>
      </div>
    </div>
  );
}

function ProtectedPatientRoute() {
  const token = localStorage.getItem('genebridge_token');
  const role = localStorage.getItem('genebridge_role');
  if (!token) {
    return <Navigate to="/login?role=patient" replace />;
  }
  if (role !== 'patient') {
    return <Navigate to="/" replace />;
  }
  return <PatientPortal />;
}

export default function App() {
  const [doctor, setDoctor] = useState(() => {
    try {
      const saved = localStorage.getItem('genebridge_doctor');
      return saved ? JSON.parse(saved) : null;
    } catch {
      return null;
    }
  });

  return (
    <ThemeProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/welcome" element={<Landing />} />
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
          <Route path="/patient-portal" element={<ProtectedPatientRoute />} />
          <Route element={<ProtectedDoctorLayout doctor={doctor} setDoctor={setDoctor} />}>
            <Route path="/" element={<Dashboard />} />
            <Route path="/patients" element={<Patients />} />
            <Route path="/patients/:id" element={<PatientDetails />} />
            <Route path="/family-tree" element={<FamilyTreePage />} />
            <Route path="/genetic-analysis" element={<GeneticAnalysis />} />
            <Route path="/assistant" element={<Assistant />} />
            <Route path="/reports" element={<Reports />} />
            <Route path="/settings" element={<Settings onDoctorUpdated={setDoctor} />} />
          </Route>
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </ThemeProvider>
  );
}
