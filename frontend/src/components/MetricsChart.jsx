import React, { useState, useEffect } from 'react';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  BarChart,
  Bar,
  PieChart,
  Pie,
  Cell
} from 'recharts';

const MetricsChart = ({ devices }) => {
  const [chartData, setChartData] = useState([]);
  const [chartType, setChartType] = useState('line');
  const [selectedMetric, setSelectedMetric] = useState('cpu_usage');

  useEffect(() => {
    if (devices.length > 0) {
      generateChartData();
    }
  }, [devices, selectedMetric, chartType]);

  const generateChartData = () => {
    const data = [];
    const now = new Date();
    const deviceKeys = devices.slice(0, 3).map(device => device.hostname || device.ip_address);
    
    for (let i = 0; i < 12; i++) {
      const time = new Date(now.getTime() - (11 - i) * 5 * 60 * 1000);
      const point = { time: time.toLocaleTimeString() };

      deviceKeys.forEach(key => {
        let value;
        switch (selectedMetric) {
          case 'cpu_usage':
            value = Math.round(Math.random() * 100);
            break;
          case 'memory_usage':
            value = Math.round(Math.random() * 100);
            break;
          case 'network_traffic':
            value = Math.round(Math.random() * 1000000);
            break;
          case 'uptime':
            value = Math.round(Math.random() * 1000000);
            break;
          default:
            value = Math.round(Math.random() * 100);
        }
        point[key] = value;
      });

      data.push(point);
    }
    
    setChartData(data);
  };

  const COLORS = ['#0088FE', '#00C49F', '#FFBB28', '#FF8042', '#8884D8'];
  const deviceKeys = devices.slice(0, 3).map(device => device.hostname || device.ip_address);

  const renderChart = () => {
    switch (chartType) {
      case 'line':
        return (
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="time" />
              <YAxis />
              <Tooltip />
              <Legend />
              {deviceKeys.map((key, index) => (
                <Line
                  key={key}
                  type="monotone"
                  dataKey={key}
                  stroke={COLORS[index % COLORS.length]}
                  strokeWidth={2}
                  dot={false}
                />
              ))}
            </LineChart>
          </ResponsiveContainer>
        );

      case 'bar':
        return (
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="time" />
              <YAxis />
              <Tooltip />
              <Legend />
              {deviceKeys.map((key, index) => (
                <Bar
                  key={key}
                  dataKey={key}
                  fill={COLORS[index % COLORS.length]}
                />
              ))}
            </BarChart>
          </ResponsiveContainer>
        );

      case 'pie':
        const pieData = deviceKeys.map((key, index) => ({
          name: key,
          value: chartData[chartData.length - 1]?.[key] || 0
        }));

        return (
          <ResponsiveContainer width="100%" height={300}>
            <PieChart>
              <Pie
                data={pieData}
                cx="50%"
                cy="50%"
                labelLine={false}
                label={({ name, value }) => `${name}: ${value}`}
                outerRadius={100}
                fill="#8884d8"
                dataKey="value"
              >
                {pieData.map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                ))}
              </Pie>
              <Tooltip />
              <Legend />
            </PieChart>
          </ResponsiveContainer>
        );

      default:
        return null;
    }
  };

  return (
    <div className="chart-container">
      <div style={{ 
        display: 'flex', 
        gap: '1rem', 
        marginBottom: '1rem',
        flexWrap: 'wrap'
      }}>
        <select
          value={selectedMetric}
          onChange={(e) => setSelectedMetric(e.target.value)}
          style={{
            padding: '0.5rem',
            border: '1px solid #ddd',
            borderRadius: '4px',
            minWidth: '150px'
          }}
        >
          <option value="cpu_usage">CPU Usage (%)</option>
          <option value="memory_usage">Memory Usage (%)</option>
          <option value="network_traffic">Network Traffic</option>
          <option value="uptime">Uptime</option>
        </select>

        <select
          value={chartType}
          onChange={(e) => setChartType(e.target.value)}
          style={{
            padding: '0.5rem',
            border: '1px solid #ddd',
            borderRadius: '4px',
            minWidth: '120px'
          }}
        >
          <option value="line">Line Chart</option>
          <option value="bar">Bar Chart</option>
          <option value="pie">Pie Chart</option>
        </select>
      </div>

      {renderChart()}

      <div style={{ 
        marginTop: '1rem', 
        fontSize: '0.875rem', 
        color: '#6b7280',
        textAlign: 'center'
      }}>
        Showing sample data for {selectedMetric.replace('_', ' ')}
      </div>
    </div>
  );
};

export default MetricsChart;