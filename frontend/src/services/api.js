import axios from 'axios';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 10000,
});

// Health check
export const getHealth = () => api.get('/health');

// Devices
export const getDevices = () => api.get('/storage/devices');
export const getDevice = (id) => api.get(`/storage/devices/${id}`);
export const getDeviceMetrics = (deviceId) => api.get(`/storage/metrics/device/${deviceId}`);
export const getDeviceStatus = (deviceId) => api.get(`/storage/devices/${deviceId}/status`);

// Alerts
export const getAlerts = (params = {}) => api.get('/notifications/alerts', { params });
export const getActiveAlerts = () => api.get('/notifications/alerts/active');
export const acknowledgeAlert = (alertId, acknowledgedBy = 'user') => 
  api.post(`/notifications/alerts/${alertId}/acknowledge`, null, { 
    params: { acknowledged_by: acknowledgedBy } 
  });

// Storage stats
export const getStorageStats = () => api.get('/storage/storage/stats');

// Metrics and Analytics
export const getMetricsSummary = (deviceId, metricName, hours = 24) =>
  api.get(`/storage/metrics/device/${deviceId}/summary`, {
    params: { metric_name: metricName, hours }
  });

export const getAnalytics = (query) => api.post('/storage/analytics/metrics', query);

export default api;