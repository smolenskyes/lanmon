import React, { useState, useEffect } from 'react';
import { getAlerts, getActiveAlerts } from '../services/api';

const AlertsPanel = () => {
  const [alerts, setAlerts] = useState([]);
  const [activeAlerts, setActiveAlerts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [view, setView] = useState('active'); // 'active' or 'all'

  useEffect(() => {
    loadAlerts();
  }, [view]);

  const loadAlerts = async () => {
    try {
      setLoading(true);
      if (view === 'active') {
        const response = await getActiveAlerts();
        setAlerts(response.data);
      } else {
        const response = await getAlerts();
        setAlerts(response.data);
      }
    } catch (error) {
      console.error('Error loading alerts:', error);
    } finally {
      setLoading(false);
    }
  };

  const getSeverityColor = (severity) => {
    switch (severity) {
      case 'critical': return '#ef4444';
      case 'warning': return '#f59e0b';
      case 'info': return '#3b82f6';
      default: return '#6b7280';
    }
  };

  if (loading) {
    return (
      <div className="loading">
        <div className="spinner"></div>
      </div>
    );
  }

  const criticalAlerts = alerts.filter(a => a.severity === 'critical').length;
  const warningAlerts = alerts.filter(a => a.severity === 'warning').length;
  const infoAlerts = alerts.filter(a => a.severity === 'info').length;

  return (
    <div className="alerts-panel">
      <div className="card">
        <div className="card-header">
          <h2 className="card-title">Alerts Management</h2>
          <div>
            <button 
              onClick={() => setView('active')}
              className={`health-status ${view === 'active' ? 'critical' : ''}`}
              style={{ marginRight: '0.5rem', cursor: 'pointer' }}
            >
              Active Alerts
            </button>
            <button 
              onClick={() => setView('all')}
              className={`health-status ${view === 'all' ? 'critical' : ''}`}
              style={{ cursor: 'pointer' }}
            >
              All Alerts
            </button>
          </div>
        </div>

        {/* Alert Statistics */}
        <div className="dashboard-grid" style={{ marginBottom: '2rem' }}>
          <div className="card">
            <h4>Total Alerts</h4>
            <div style={{ fontSize: '1.5rem', fontWeight: 'bold' }}>
              {alerts.length}
            </div>
          </div>
          <div className="card">
            <h4>Critical</h4>
            <div style={{ fontSize: '1.5rem', fontWeight: 'bold', color: '#ef4444' }}>
              {criticalAlerts}
            </div>
          </div>
          <div className="card">
            <h4>Warning</h4>
            <div style={{ fontSize: '1.5rem', fontWeight: 'bold', color: '#f59e0b' }}>
              {warningAlerts}
            </div>
          </div>
          <div className="card">
            <h4>Info</h4>
            <div style={{ fontSize: '1.5rem', fontWeight: 'bold', color: '#3b82f6' }}>
              {infoAlerts}
            </div>
          </div>
        </div>

        {/* Alerts List */}
        <div className="alerts-list">
          {alerts.map(alert => (
            <div key={alert.id} className={`alert-item ${alert.severity}`}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'start' }}>
                <div style={{ flex: 1 }}>
                  <div className="alert-message">{alert.message}</div>
                  <div className="alert-time">
                    {new Date(alert.created_at).toLocaleString()} - {alert.device_ip}
                  </div>
                  {alert.metric_name && (
                    <div style={{ fontSize: '0.875rem', color: '#6b7280', marginTop: '0.25rem' }}>
                      Metric: {alert.metric_name} = {alert.metric_value}
                      {alert.threshold_value && ` (Threshold: ${alert.threshold_value})`}
                    </div>
                  )}
                </div>
                <div style={{ 
                  padding: '0.25rem 0.5rem',
                  borderRadius: '4px',
                  color: 'white',
                  backgroundColor: getSeverityColor(alert.severity),
                  fontSize: '0.875rem',
                  fontWeight: '500',
                  marginLeft: '1rem'
                }}>
                  {alert.severity.toUpperCase()}
                </div>
              </div>
              {alert.is_acknowledged && (
                <div style={{ 
                  fontSize: '0.875rem', 
                  color: '#10b981',
                  marginTop: '0.5rem'
                }}>
                  ✅ Acknowledged by {alert.acknowledged_by} at {alert.acknowledged_at ? new Date(alert.acknowledged_at).toLocaleString() : 'N/A'}
                </div>
              )}
            </div>
          ))}
        </div>

        {alerts.length === 0 && (
          <div style={{ textAlign: 'center', padding: '2rem', color: '#6b7280' }}>
            {view === 'active' ? 'No active alerts' : 'No alerts found'}
          </div>
        )}
      </div>
    </div>
  );
};

export default AlertsPanel;