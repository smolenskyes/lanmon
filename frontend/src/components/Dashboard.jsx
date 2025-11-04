import React, { useState, useEffect } from 'react';
import { getDevices, getAlerts, getHealth, getStorageStats } from '../services/api';
import MetricsChart from './MetricsChart';

const Dashboard = () => {
  const [devices, setDevices] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [systemHealth, setSystemHealth] = useState({});
  const [storageStats, setStorageStats] = useState({});
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadDashboardData();
    const interval = setInterval(loadDashboardData, 30000);
    return () => clearInterval(interval);
  }, []);

  const loadDashboardData = async () => {
    try {
      const [devicesRes, alertsRes, healthRes, statsRes] = await Promise.all([
        getDevices(),
        getAlerts(),
        getHealth(),
        getStorageStats()
      ]);

      setDevices(devicesRes.data);
      setAlerts(alertsRes.data);
      setSystemHealth(healthRes.data);
      setStorageStats(statsRes.data);
    } catch (error) {
      console.error('Error loading dashboard data:', error);
    } finally {
      setLoading(false);
    }
  };

  const getHealthStatus = (device) => {
    if (!device.last_seen) return 'critical';
    const lastSeen = new Date(device.last_seen);
    const now = new Date();
    const diffMinutes = (now - lastSeen) / (1000 * 60);
    
    if (diffMinutes > 5) return 'critical';
    if (diffMinutes > 2) return 'warning';
    return 'healthy';
  };

  if (loading) {
    return (
      <div className="loading">
        <div className="spinner"></div>
      </div>
    );
  }

  const onlineDevices = devices.filter(d => getHealthStatus(d) === 'healthy').length;
  const warningDevices = devices.filter(d => getHealthStatus(d) === 'warning').length;
  const criticalDevices = devices.filter(d => getHealthStatus(d) === 'critical').length;

  return (
    <div className="dashboard">
      <div className="card">
        <div className="card-header">
          <h2 className="card-title">Network Dashboard</h2>
          <div className="health-summary">
            <span className="health-status healthy">Healthy: {onlineDevices}</span>
            <span className="health-status warning">Warning: {warningDevices}</span>
            <span className="health-status critical">Critical: {criticalDevices}</span>
          </div>
        </div>

        <div className="dashboard-grid">
          <div className="card">
            <h3>System Health</h3>
            <div style={{ fontSize: '2rem', fontWeight: 'bold', color: 
              systemHealth.status === 'healthy' ? '#10b981' : 
              systemHealth.status === 'degraded' ? '#f59e0b' : '#ef4444'
            }}>
              {systemHealth.status?.toUpperCase()}
            </div>
          </div>

          <div className="card">
            <h3>Total Devices</h3>
            <div style={{ fontSize: '2rem', fontWeight: 'bold', color: '#667eea' }}>
              {devices.length}
            </div>
          </div>

          <div className="card">
            <h3>Active Alerts</h3>
            <div style={{ fontSize: '2rem', fontWeight: 'bold', color: '#ef4444' }}>
              {alerts.filter(a => !a.is_acknowledged).length}
            </div>
          </div>

          <div className="card">
            <h3>Metrics Collected</h3>
            <div style={{ fontSize: '2rem', fontWeight: 'bold', color: '#8b5cf6' }}>
              {storageStats.metrics_last_24h?.toLocaleString() || 0}
            </div>
          </div>
        </div>
      </div>

      <div className="dashboard-grid">
        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Device Status</h3>
          </div>
          <div className="devices-grid">
            {devices.slice(0, 6).map(device => (
              <div key={device.id} className={`device-card ${getHealthStatus(device)}`}>
                <h4>{device.hostname || device.ip_address}</h4>
                <p>IP: {device.ip_address}</p>
                <p>Type: {device.device_type}</p>
                <p>Last Seen: {device.last_seen ? new Date(device.last_seen).toLocaleString() : 'Never'}</p>
              </div>
            ))}
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Recent Alerts</h3>
          </div>
          <div className="alerts-list">
            {alerts.slice(0, 5).map(alert => (
              <div key={alert.id} className={`alert-item ${alert.severity}`}>
                <div className="alert-message">{alert.message}</div>
                <div className="alert-time">
                  {new Date(alert.created_at).toLocaleTimeString()} - {alert.device_ip}
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <h3 className="card-title">Network Metrics</h3>
        </div>
        <MetricsChart devices={devices} />
      </div>
    </div>
  );
};

export default Dashboard;