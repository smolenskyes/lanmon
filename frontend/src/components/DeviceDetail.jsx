import React, { useState, useEffect } from 'react';
import { useParams } from 'react-router-dom';
import { getDevices, getDeviceMetrics } from '../services/api';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer
} from 'recharts';

const DeviceDetail = () => {
  const { id } = useParams();
  const [device, setDevice] = useState(null);
  const [metrics, setMetrics] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selectedMetric, setSelectedMetric] = useState('cpu_usage');

  useEffect(() => {
    loadDeviceData();
  }, [id]);

  const loadDeviceData = async () => {
    try {
      setLoading(true);
      const devicesResponse = await getDevices();
      const deviceData = devicesResponse.data.find(d => d.id === parseInt(id));
      
      if (deviceData) {
        setDevice(deviceData);
        // Load sample metrics data
        const sampleMetrics = generateSampleMetrics();
        setMetrics(sampleMetrics);
      }
    } catch (error) {
      console.error('Error loading device data:', error);
    } finally {
      setLoading(false);
    }
  };

  const generateSampleMetrics = () => {
    const data = [];
    const now = new Date();
    
    for (let i = 0; i < 20; i++) {
      const time = new Date(now.getTime() - (19 - i) * 5 * 60 * 1000);
      data.push({
        time: time.toLocaleTimeString(),
        cpu_usage: Math.round(Math.random() * 100),
        memory_usage: Math.round(Math.random() * 100),
        network_in: Math.round(Math.random() * 1000000),
        network_out: Math.round(Math.random() * 800000),
      });
    }
    
    return data;
  };

  const getHealthStatus = () => {
    if (!device?.last_seen) return 'critical';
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

  if (!device) {
    return (
      <div className="card">
        <div style={{ textAlign: 'center', padding: '2rem', color: '#6b7280' }}>
          Device not found
        </div>
      </div>
    );
  }

  const status = getHealthStatus();
  const statusColor = status === 'healthy' ? '#10b981' : status === 'warning' ? '#f59e0b' : '#ef4444';

  return (
    <div className="device-detail">
      {/* Device Header */}
      <div className="card">
        <div className="card-header">
          <h2 className="card-title">{device.hostname || device.ip_address}</h2>
          <div className="health-summary">
            <span className={`health-status ${status}`}>
              Status: {status.toUpperCase()}
            </span>
          </div>
        </div>

        <div className="dashboard-grid grid-3">
          <div className="card">
            <h4>Basic Information</h4>
            <p><strong>IP Address:</strong> {device.ip_address}</p>
            <p><strong>Type:</strong> {device.device_type || 'Unknown'}</p>
            <p><strong>Vendor:</strong> {device.vendor || 'Unknown'}</p>
            <p><strong>Model:</strong> {device.model || 'Unknown'}</p>
          </div>

          <div className="card">
            <h4>Monitoring</h4>
            <p><strong>SNMP Community:</strong> {device.snmp_community}</p>
            <p><strong>Polling Interval:</strong> {device.polling_interval}s</p>
            <p><strong>Last Polled:</strong> {device.last_polled ? new Date(device.last_polled).toLocaleString() : 'Never'}</p>
            <p><strong>Last Seen:</strong> {device.last_seen ? new Date(device.last_seen).toLocaleString() : 'Never'}</p>
          </div>

          <div className="card">
            <h4>Quick Stats</h4>
            <p><strong>Uptime:</strong> {Math.round(Math.random() * 1000000).toLocaleString()}s</p>
            <p><strong>Interfaces:</strong> {Math.round(Math.random() * 10)}</p>
            <p><strong>CPU Usage:</strong> {metrics[metrics.length - 1]?.cpu_usage || 0}%</p>
            <p><strong>Memory Usage:</strong> {metrics[metrics.length - 1]?.memory_usage || 0}%</p>
          </div>
        </div>
      </div>

      {/* Metrics Charts */}
      <div className="card">
        <div className="card-header">
          <h3 className="card-title">Performance Metrics</h3>
          <select
            value={selectedMetric}
            onChange={(e) => setSelectedMetric(e.target.value)}
            style={{
              padding: '0.5rem',
              border: '1px solid #ddd',
              borderRadius: '4px'
            }}
          >
            <option value="cpu_usage">CPU Usage</option>
            <option value="memory_usage">Memory Usage</option>
            <option value="network_in">Network In</option>
            <option value="network_out">Network Out</option>
          </select>
        </div>

        <ResponsiveContainer width="100%" height={300}>
          <LineChart data={metrics}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="time" />
            <YAxis />
            <Tooltip />
            <Legend />
            <Line
              type="monotone"
              dataKey={selectedMetric}
              stroke={statusColor}
              strokeWidth={2}
              dot={false}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>

      {/* Interface Information */}
      <div className="card">
        <div className="card-header">
          <h3 className="card-title">Network Interfaces</h3>
        </div>
        <div className="dashboard-grid grid-2">
          {['eth0', 'eth1', 'lo', 'vlan1'].map(iface => (
            <div key={iface} className="card">
              <h4>Interface {iface}</h4>
              <p><strong>Status:</strong> <span style={{ color: '#10b981' }}>UP</span></p>
              <p><strong>Speed:</strong> {iface === 'lo' ? 'N/A' : '1 Gbps'}</p>
              <p><strong>MAC Address:</strong> 00:1B:44:11:3A:B7</p>
              <p><strong>IP Address:</strong> {iface === 'eth0' ? device.ip_address : 'N/A'}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

export default DeviceDetail;