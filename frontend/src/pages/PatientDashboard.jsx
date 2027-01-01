import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import VoiceAssistant from '../components/VoiceAssistant';

export default function PatientDashboard() {
  const [analysis, setAnalysis] = useState(null);
  const [doctors, setDoctors] = useState([]);
  const [slots, setSlots] = useState([]);
  const [selectedHospital, setSelectedHospital] = useState(null);
  const [selectedDoctor, setSelectedDoctor] = useState('');
  const [selectedSlot, setSelectedSlot] = useState('');
  const [bookingMsg, setBookingMsg] = useState('');

  useEffect(() => {
    fetch('http://127.0.0.1:8000/doctors/')
      .then((r) => r.json())
      .then((data) => setDoctors(Array.isArray(data) ? data : []))
      .catch(() => {});
  }, []);

  const handleSelectHospital = (hospital) => {
    setSelectedHospital(hospital);
    setBookingMsg('');
    fetch(`http://127.0.0.1:8000/slots/?hospital_id=${hospital.id}`)
      .then((r) => r.json())
      .then((data) => setSlots(Array.isArray(data) ? data.filter((s) => !s.is_booked) : []))
      .catch(() => setSlots([]));
  };

  const handleBookAppointment = async () => {
    if (!selectedHospital || !selectedDoctor || !selectedSlot) {
      setBookingMsg('Please select a hospital, doctor, and time slot.');
      return;
    }
    try {
      const res = await fetch('http://127.0.0.1:8000/appointments/book', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          doctor_id: Number(selectedDoctor),
          hospital_id: selectedHospital.id,
          slot_id: Number(selectedSlot),
          symptoms: analysis ? analysis.original_patient_statement : 'General consultation',
        }),
      });
      if (!res.ok) throw new Error('Booking failed or slot already taken.');
      setBookingMsg('✅ Appointment booked successfully!');
    } catch (err) {
      setBookingMsg(`❌ ${err.message}`);
    }
  };

  return (
    <div>
      <nav className="navbar">
        <h1>🏥 Smart Hospital — Patient Portal</h1>
        <div className="nav-links">
          <Link to="/patient" className="active">Patient</Link>
          <Link to="/doctor">Doctor</Link>
          <Link to="/admin">Admin</Link>
        </div>
      </nav>

      <div className="disclaimer-banner">
        ⚠️ Preliminary AI-assisted health summary — NOT a medical diagnosis. Always consult a qualified doctor.
      </div>

      <div className="container">
        <VoiceAssistant onAnalysisComplete={(data) => setAnalysis(data)} />

        {analysis && (
          <>
            {analysis.emergency_safety_notice && (
              <div className="emergency-banner">
                🚨 {analysis.emergency_safety_notice}
              </div>
            )}

            <div className="grid-2">
              <div className="card">
                <h3>📋 Structured Symptom Summary</h3>
                <p><strong>Language:</strong> {analysis.language}</p>
                <p><strong>Original Statement:</strong> "{analysis.original_patient_statement}"</p>
                <p><strong>Duration:</strong> {analysis.duration}</p>
                <div style={{ marginTop: '0.5rem' }}>
                  <strong>Extracted Symptoms:</strong><br />
                  {analysis.current_symptoms.map((s, i) => (
                    <span key={i} className="badge">{s}</span>
                  ))}
                </div>
              </div>

              <div className="card">
                <h3>🏥 Recommended Department</h3>
                <p style={{ fontSize: '1.2rem', fontWeight: '700', color: 'var(--primary)' }}>
                  {analysis.department_recommendation.department}
                </p>
                <p style={{ marginTop: '0.5rem' }}>{analysis.department_recommendation.reason}</p>
                <p style={{ fontSize: '0.85rem', color: 'var(--muted)', marginTop: '0.5rem' }}>
                  {analysis.department_recommendation.disclaimer}
                </p>
              </div>
            </div>

            <div className="card">
              <h3>📝 AI-Assisted Medical History Summary</h3>
              <p>{analysis.ai_generated_summary}</p>
              <p style={{ fontSize: '0.85rem', color: 'var(--muted)', marginTop: '0.5rem' }}>
                {analysis.disclaimer}
              </p>
            </div>

            <div className="card">
              <h3>🏨 Recommended Hospitals & Appointment Booking</h3>
              <div className="grid-2">
                {analysis.hospital_recommendations.map((h) => (
                  <div
                    key={h.id}
                    className="card"
                    style={{
                      border: selectedHospital?.id === h.id ? '2px solid var(--primary)' : '1px solid var(--border)',
                      marginBottom: 0,
                    }}
                  >
                    <h4>{h.name}</h4>
                    <p style={{ color: 'var(--muted)', fontSize: '0.9rem' }}>{h.location}</p>
                    <ul style={{ margin: '0.5rem 0 1rem 1.2rem', fontSize: '0.9rem' }}>
                      {h.reasons.map((r, idx) => (
                        <li key={idx}>{r}</li>
                      ))}
                    </ul>
                    <button className="btn btn-primary" onClick={() => handleSelectHospital(h)}>
                      Select Hospital
                    </button>
                  </div>
                ))}
              </div>

              {selectedHospital && (
                <div style={{ marginTop: '1.5rem', paddingTop: '1rem', borderTop: '1px solid var(--border)' }}>
                  <h4>Book Appointment at {selectedHospital.name}</h4>
                  <div className="grid-2" style={{ marginTop: '0.75rem' }}>
                    <div className="input-group">
                      <label>Select Doctor</label>
                      <select value={selectedDoctor} onChange={(e) => setSelectedDoctor(e.target.value)}>
                        <option value="">-- Choose Doctor --</option>
                        {doctors.map((d) => (
                          <option key={d.id} value={d.id}>
                            Doctor #{d.id} — {d.specialization} ({d.experience_years} yrs)
                          </option>
                        ))}
                      </select>
                    </div>
                    <div className="input-group">
                      <label>Available Time Slots</label>
                      <select value={selectedSlot} onChange={(e) => setSelectedSlot(e.target.value)}>
                        <option value="">-- Choose Slot --</option>
                        {slots.map((s) => (
                          <option key={s.id} value={s.id}>
                            {new Date(s.start_time).toLocaleString()}
                          </option>
                        ))}
                      </select>
                    </div>
                  </div>
                  <button className="btn btn-primary" onClick={handleBookAppointment}>
                    Confirm Appointment Booking
                  </button>
                  {bookingMsg && <p style={{ marginTop: '0.75rem', fontWeight: '600' }}>{bookingMsg}</p>}
                </div>
              )}
            </div>
          </>
        )}
      </div>
    </div>
  );
}
