import axios from 'axios';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL;

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Add token to requests
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Handle errors
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('token');
      localStorage.removeItem('user');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

export const authApi = {
  login: (email: string, password: string) => api.post('/api/auth/login', { email, password }),
  logout: () => api.post('/api/auth/logout'),
};

export const dashboardApi = {
  getSummary: () => api.get('/api/dashboard/summary'),
  getMetrics: () => api.get('/api/dashboard/metrics'),
};

export const agentApi = {
  list: () => api.get('/api/agents'),
  chat: (query: string) => api.post('/api/agents/chat', { query }),
  getAgentStatus: () => api.get('/api/agents/status'),
  getSummary: () => api.get('/api/agents/summary'),
  executeTask: (agentId: string, task: string) =>
    api.post(`/api/agents/${agentId}/execute`, { input: task, context: {} }),
};

export const reportsApi = {
  list: () => api.get('/api/reports'),
  get: (reportId: string) => api.get(`/api/reports/${reportId}`),
  generate: (type: string, params: any) =>
    api.post('/api/reports/generate', { report_type: type, date_range: params?.date_range || {} }),
};

export const integrationsApi = {
  list: () => api.get('/api/integrations'),
  connect: (service: string, credentials: any) =>
    api.post(`/api/integrations/${service}/connect`, credentials),
  disconnect: (service: string) =>
    api.delete(`/api/integrations/${service}/disconnect`),
  getStatus: (service: string) => api.get(`/api/integrations/${service}/status`),
};

export const chatApi = {
  sendMessage: (message: string, conversationId?: string) =>
    api.post('/api/chat', { message, conversation_id: conversationId }),
  getConversations: () => api.get('/api/chat/conversations'),
  getConversation: (id: string) => api.get(`/api/chat/conversations/${id}`),
};

export default api;
