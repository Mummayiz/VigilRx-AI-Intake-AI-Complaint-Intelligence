import axios from 'axios';

/**
 * Central axios instance for all backend calls.
 * Base URL is configurable via VITE_API_BASE_URL and defaults to the Vite proxy.
 */
const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api/v1',
  timeout: 120000,
  headers: { 'Content-Type': 'application/json' },
});

// Normalise error messages so slices/thunks get a clean string.
api.interceptors.response.use(
  (response) => response,
  (error) => {
    const detail =
      error.response?.data?.detail ||
      error.message ||
      'Unexpected error contacting the server.';
    return Promise.reject(new Error(detail));
  }
);

export const complaintApi = {
  uploadDocument: (file, onUploadProgress) => {
    const form = new FormData();
    form.append('file', file);
    return api.post('/upload', form, {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress,
    });
  },
  extract: (payload) => api.post('/extract', payload),
  editComplaint: (payload) => api.post('/edit-complaint', payload),
  editDocument: (payload) => api.post('/edit-document', payload),
  riskAssessment: (payload) => api.post('/risk-assessment', payload),
  chat: (payload) => api.post('/chat', payload),
  save: (payload) => api.post('/complaints', payload),
  list: (params) => api.get('/complaints', { params }),
  get: (id) => api.get(`/complaints/${id}`),
};

export default api;
