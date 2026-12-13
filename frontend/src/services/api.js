import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('genebridge_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401 && !window.location.pathname.includes('/login')) {
      localStorage.removeItem('genebridge_token');
      localStorage.removeItem('genebridge_doctor');
      localStorage.removeItem('genebridge_role');
      localStorage.removeItem('genebridge_patient_account');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

export const authAPI = {
  config: () => api.get('/api/auth/config'),
  login: (data) => api.post('/api/auth/login', data),
  register: (data) => api.post('/api/auth/register', data),
  forgotPassword: (email) => api.post('/api/auth/forgot-password', { email }),
  me: () => api.get('/api/auth/me'),
  updateProfile: (data) => api.put('/api/auth/profile', data),
};

export const patientPortalAPI = {
  register: (data) => api.post('/api/patient-portal/register', data),
  login: (data) => api.post('/api/patient-portal/login', data),
  dashboard: () => api.get('/api/patient-portal/dashboard'),
  updateProfile: (data) => api.put('/api/patient-portal/profile', data),
  addFamilyMember: (data) => api.post('/api/patient-portal/family', data),
  updateConsent: (data) => api.post('/api/patient-portal/consent', data),
  uploadReport: (data) => api.post('/api/patient-portal/reports/upload', data),
};

export const dashboardAPI = {
  getStats: () => api.get('/api/dashboard/stats'),
};

export const patientsAPI = {
  list: (params = {}) => api.get('/api/patients', { params }),
  get: (id) => api.get(`/api/patients/${id}`),
  create: (data) => api.post('/api/patients', data),
  update: (id, data) => api.put(`/api/patients/${id}`, data),
  remove: (id) => api.delete(`/api/patients/${id}`),
};

export const familyAPI = {
  list: (patientId) => api.get(`/api/patients/${patientId}/family`),
  create: (patientId, data) => api.post(`/api/patients/${patientId}/family`, data),
  update: (patientId, memberId, data) =>
    api.put(`/api/patients/${patientId}/family/${memberId}`, data),
  remove: (patientId, memberId) =>
    api.delete(`/api/patients/${patientId}/family/${memberId}`),
};

export const geneticsAPI = {
  getConditions: () => api.get('/api/genetics/conditions'),
  calculate: (data) => api.post('/api/genetics/calculate', data),
  listAssessments: (patientId) =>
    api.get('/api/genetics/assessments', { params: patientId ? { patient_id: patientId } : {} }),
};

export const cdsAPI = {
  getForPatient: (patientId) => api.get(`/api/cds/patient/${patientId}`),
  addNote: (patientId, data) => api.post(`/api/cds/patient/${patientId}/notes`, data),
};

export const mlAPI = {
  getMetrics: () => api.get('/api/ml/metrics'),
  triage: (data) => api.post('/api/ml/triage', data),
};

export const auditAPI = {
  getLogs: (limit = 50) => api.get('/api/audit/logs', { params: { limit } }),
};

export const assistantAPI = {
  getReferences: () => api.get('/api/assistant/references'),
  query: (data) => api.post('/api/assistant/query', data),
};

export const reportsAPI = {
  generatePdf: (data) =>
    api.post('/api/reports/generate', data, {
      responseType: 'blob',
    }),
  generateClinical: (data) => api.post('/api/reports/clinical', data),
  history: (patientId) => api.get(`/api/reports/history/${patientId}`),
  downloadSavedPdf: (reportId) =>
    api.get(`/api/reports/${reportId}/pdf`, {
      responseType: 'blob',
    }),
};

export const systemAPI = {
  health: () => api.get('/api/health'),
};

export default api;
