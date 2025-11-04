import React, { useState, useEffect } from 'react';
import { getDevices } from '../services/api';

const DeviceList = () => {
  const [devices, setDevices] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadDevices();
  }, []);

  const loadDevices = async () => {
    try {
      const response = await getDevices();
      setDevices(response.data);
    } catch (error) {
      console.error('Error loading devices:', error);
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

  const getStatusIcon = (status) => {
    switch (status) {
      case 'healthy': return '🟢';
      case 'warning': return '🟡';
      case 'critical': return '🔴';
      default: return '⚫';
    }
  };

  if (loading) {
    return (
      <div className="loading">
        <div className="spinner"></div>
      </div>
    );
  }

  return (
    <div className="device-list">
      <div className="card">
        <div className="card-header">
          <h2 className="card-title">Network Devices</h2>
          <span>Total: {devices.length} devices</span>
        </div>

        <div className="devices-grid">
          {devices.map(device => {
            const status = getHealthStatus(device);
            return (
              <div key={device.id} className={`device-card ${status}`}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'start' }}>
                  <div>
                    <h4>{device.hostname || device.ip_address}</h4>
                    <p>IP: {device.ip_address}</p>
                    <p>Type: {device.device_type || 'Unknown'}</p>
                    <p>Vendor: {device.vendor || 'Unknown'}</p>
                    {device.last_seen && (
                      <p>Last seen: {new Date(device.last_seen).toLocaleString()}</p>
                    )}
                  </div>
                  <div style={{ fontSize: '1.5rem' }}>
                    {getStatusIcon(status)}
                  </div>
                </div>
                <div style={{ 
                  marginTop: '1rem', 
                  padding: '0.5rem', 
                  backgroundColor: '#f8f9fa',
                  borderRadius: '4px',
                  fontSize: '0.875rem'
                }}>
                  Status: <span style={{ 
                    color: status === 'healthy' ? '#10b981' : 
                           status === 'warning' ? '#f59e0b' : '#ef4444',
                    fontWeight: '500'
                  }}>
                    {status.charAt(0).toUpperCase() + status.slice(1)}
                  </span>
                </div>
              </div>
            );
          })}
        </div>

        {devices.length === 0 && (
          <div style={{ textAlign: 'center', padding: '2rem', color: '#6b7280' }}>
            No devices found in the system.
          </div>
        )}
      </div>
    </div>
  );
};

export default DeviceList;