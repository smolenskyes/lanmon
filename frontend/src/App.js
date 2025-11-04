import React from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import Navigation from './components/Navigation';
import Dashboard from './components/Dashboard';
import DeviceList from './components/DeviceList';
import AlertsPanel from './components/AlertsPanel';
import DeviceDetail from './components/DeviceDetail';
import './App.css';

function App() {
  return (
    <Router>
      <div className="App">
        <header className="app-header">
          <h1>LAN Monitoring System</h1>
        </header>
        <Navigation />
        <main className="app-main">
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/devices" element={<DeviceList />} />
            <Route path="/devices/:id" element={<DeviceDetail />} />
            <Route path="/alerts" element={<AlertsPanel />} />
          </Routes>
        </main>
      </div>
    </Router>
  );
}

export default App;