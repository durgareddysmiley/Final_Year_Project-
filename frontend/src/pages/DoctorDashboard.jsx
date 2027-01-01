import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';

export default function DoctorDashboard() {
  const [historyData, setHistoryData] = useState(null);
  const [selectedVisit, setSelectedVisit] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    // Load Demo Patient (ID 1) history for demonstration
    fetch('http://127.0.0.1:8000/ai/patient-history/1')
      .then((r) => {
        if (!r.ok) throw new Error('Could not load patient summary (login may be required or no records yet).');
        return r.json();
      })
      .then((data) => setHistoryData(data))
      .catch((err) => setError(err.message));
  }, []);

  return (
    <div>
      <nav className="navbar">
        <h1>🩺 Smart Hospital — Doctor Dashboard</h1>
        <div className="nav-links">
          <Link to="/patient">Patient</Link>
          <Link to="/doctor" className="active">Doctor</Link>
          <Link to="/admin">Admin</Link>
        </div>
      </nav>

      <div className="disclaimer-banner">
        AI-Assisted Patient Summary is for quick history review only. The attending doctor makes all clinical & treatment decisions.
      </div>

      <div className="container">
        {error && <div className="card">{error}</div>}

        {historyData && (
          <>
            <div className="grid-2">
              <div className="card">
                <h3>👤 Patient Information (Demo)</h3>
                <p><strong>Name:</strong> Ramesh Kumar</p>
                <p><strong>Age / Gender:</strong> 34 / Male</p>
                <p><strong>Allergies:</strong> Penicillin</p>
                <p><strong>Known Conditions:</strong> Mild Seasonal Asthma</p>
              </div>

              <div className="card">
                <h3>🤖 AI-Assisted Patient Summary</h3>
                <p>{historyData.latest_summary?.ai_generated_summary}</p>
                {historyData.latest_summary?.original_patient_statement && (
                  <p style={{ marginTop: '0.75rem', fontSize: '0.9rem', color: 'var(--muted)' }}>
                    <strong>Original Patient Statement:</strong> "{historyData.latest_summary.original_patient_statement}"
                  </p>
                )}
              </div>
            </div>

            <div className="grid-2">
              <div className="card">
                <h3>📅 Patient Medical Timeline</h3>
                {historyData.timeline?.map((v) => (
                  <div
                    key={v.visit_id}
                    className="timeline-item"
                    style={{ cursor: 'pointer' }}
                    onClick={() => setSelectedVisit(v)}
                  >
                    <strong>{new Date(v.visit_date).toLocaleDateString()} — {v.department_name}</strong>
                    {v.is_relevant && <span className="badge badge-relevant" style={{ marginLeft: '0.5rem' }}>Relevant</span>}
                    <p style={{ fontSize: '0.9rem', color: 'var(--muted)' }}>{v.chief_complaint}</p>
                  </div>
                ))}
              </div>

              <div className="card">
                <h3>💊 Previous Prescriptions (Historical Records)</h3>
                {historyData.prescriptions?.length === 0 && <p>No previous prescriptions.</p>}
                {historyData.prescriptions?.map((p, i) => (
                  <div key={i} style={{ marginBottom: '0.75rem', paddingBottom: '0.5rem', borderBottom: '1px solid #eee' }}>
                    <strong>{p.medicine}</strong> <span className="badge">{p.status}</span>
                    <div style={{ fontSize: '0.85rem', color: 'var(--muted)' }}>
                      Date: {p.date} | {p.dosage}
                    </div>
                  </div>
                ))}

                <h3 style={{ marginTop: '1.5rem' }}>🔬 Previous Tests & Equipment</h3>
                {historyData.tests?.map((t, i) => (
                  <div key={i} style={{ marginBottom: '0.75rem' }}>
                    <strong>{t.test_name}</strong> ({t.report_status})
                    <div style={{ fontSize: '0.85rem', color: 'var(--muted)' }}>
                      Date: {t.date} {t.equipment ? `| Equipment: ${t.equipment}` : ''}
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {selectedVisit && (
              <div className="card">
                <h3>📄 Visit Details ({new Date(selectedVisit.visit_date).toLocaleDateString()})</h3>
                <p><strong>Department:</strong> {selectedVisit.department_name}</p>
                <p><strong>Chief Complaint:</strong> {selectedVisit.chief_complaint}</p>
                <p><strong>Doctor Notes:</strong> {selectedVisit.doctor_notes?.join('; ') || 'None'}</p>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}
