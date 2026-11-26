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
    if (error.response?.status === 401 && typeof window !== 'undefined' && !window.location.pathname.startsWith('/login')) {
      localStorage.removeItem('token');
      localStorage.removeItem('user');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

export const authApi = {
  login: (email: string, password: string) => api.post('/api/auth/login', { email, password }),
  register: (email: string, password: string, full_name: string) =>
    api.post('/api/auth/register', { email, password, full_name }),
  status: () => api.get('/api/auth/status'),
  logout: () => api.post('/api/auth/logout'),
};

export const dashboardApi = {
  getSummary: () => api.get('/api/dashboard/summary'),
  getMetrics: () => api.get('/api/dashboard/metrics'),
  getFormattedAgentLogs: (params?: { agent_id?: string; limit?: number; full_detail?: boolean }) =>
    api.get('/api/dashboard/agent-logs/formatted', { params }),
  getAgentLogsSummary: () => api.get('/api/dashboard/agent-logs/summary'),
  getAgentLogsTable: (params?: { agent_id?: string }) =>
    api.get('/api/dashboard/agent-logs/table', { params }),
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
    api.post('/api/reports/generate', {
      report_type: type,
      date_range: params?.date_range || {},
      include_full_tables: params?.include_full_tables ?? true,
      force_refresh: params?.force_refresh ?? false,
    }),
  forecastingAnalysis: () => api.get('/api/reports/forecasting-pricing-analysis'),
  mlSubmission: (forceRefresh = false) => api.get('/api/reports/ml/submission-report', { params: { force_refresh: forceRefresh } }),
    getAutoReportsConfig: () => api.get('/api/reports/auto-reports/config'),
    updateAutoReportsConfig: (config: {
      enabled?: boolean;
      frequency?: string;
      time_utc?: string;
      weekday?: number;
      report_types?: string[];
      include_forecast_diagnostics?: boolean;
      recipients?: string[];
    }) => api.put('/api/reports/auto-reports/config', config),
    triggerAutoReports: () => api.post('/api/reports/auto-reports/trigger'),
    listAutoReportRuns: (limit = 20) => api.get('/api/reports/auto-reports/runs', { params: { limit } }),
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
