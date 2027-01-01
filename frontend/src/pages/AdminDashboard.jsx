import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';

export default function AdminDashboard() {
  const [hospitals, setHospitals] = useState([]);
  const [departments, setDepartments] = useState([]);

  useEffect(() => {
    fetch('http://127.0.0.1:8000/hospitals/')
      .then((r) => r.json())
      .then((data) => setHospitals(Array.isArray(data) ? data : []))
      .catch(() => {});

    fetch('http://127.0.0.1:8000/departments/')
      .then((r) => r.json())
      .then((data) => setDepartments(Array.isArray(data) ? data : []))
      .catch(() => {});
  }, []);

  return (
    <div>
      <nav className="navbar">
        <h1>⚙️ Smart Hospital — Admin Portal</h1>
        <div className="nav-links">
          <Link to="/patient">Patient</Link>
          <Link to="/doctor">Doctor</Link>
          <Link to="/admin" className="active">Admin</Link>
        </div>
      </nav>

      <div className="container">
        <div className="grid-2">
          <div className="card">
            <h3>🏥 Registered Hospitals</h3>
            {hospitals.map((h) => (
              <div key={h.id} style={{ marginBottom: '0.75rem', paddingBottom: '0.5rem', borderBottom: '1px solid #eee' }}>
                <strong>{h.name}</strong> — {h.location}
                <div style={{ fontSize: '0.85rem', color: 'var(--muted)' }}>
                  Rating: {h.rating}/5.0 | Distance: {h.distance_km} km
                </div>
              </div>
            ))}
          </div>

          <div className="card">
            <h3>🏬 Medical Departments</h3>
            {departments.map((d) => (
              <div key={d.id} style={{ marginBottom: '0.5rem' }}>
                <span className="badge">{d.name}</span>
                <span style={{ fontSize: '0.9rem', color: 'var(--muted)' }}>{d.description}</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
