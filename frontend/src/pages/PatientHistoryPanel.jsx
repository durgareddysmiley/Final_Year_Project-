import React, { useState, useEffect } from 'react';

const API = 'http://localhost:8000';

const priorityColor = {
    EMERGENCY: '#ef4444',
    URGENT: '#f59e0b',
    NORMAL: '#10b981',
};

const priorityClass = {
    EMERGENCY: 'danger',
    URGENT: 'warning',
    NORMAL: 'success',
};

export default function PatientHistoryPanel({ patientUserId, onClose }) {
    const [data, setData] = useState(null);
    const [loading, setLoading] = useState(true);
    const [expandedVisit, setExpandedVisit] = useState(null);

    useEffect(() => {
        if (!patientUserId) return;
        setLoading(true);
        fetch(`${API}/patients/${patientUserId}/history`)
            .then(r => r.json())
            .then(d => { setData(d); setLoading(false); })
            .catch(() => setLoading(false));
    }, [patientUserId]);

    if (!patientUserId) return null;

    return (
        <div className="panel-overlay" onClick={onClose}>
            <div className="history-panel glass fade-in" onClick={e => e.stopPropagation()}>
                <button className="panel-close" onClick={onClose}>✕</button>

                {loading && <div className="panel-loading">Loading patient history...</div>}

                {!loading && data && (
                    <>
                        {/* ── Profile Card ── */}
                        <div className="profile-card">
                            <div className="profile-avatar">
                                {data.profile.full_name?.charAt(0).toUpperCase()}
                            </div>
                            <div className="profile-info">
                                <h2>{data.profile.full_name}</h2>
                                <div className="profile-meta">
                                    {data.profile.age && <span>Age: <b>{data.profile.age}</b></span>}
                                    {data.profile.gender && <span>Gender: <b>{data.profile.gender}</b></span>}
                                    {data.profile.blood_group && (
                                        <span className="blood-badge">{data.profile.blood_group}</span>
                                    )}
                                </div>
                                {data.profile.chronic_conditions && (
                                    <div className="profile-tag-row">
                                        <span className="tag-label">Chronic:</span>
                                        {data.profile.chronic_conditions.split(',').map(c => (
                                            <span key={c} className="tag tag-orange">{c.trim()}</span>
                                        ))}
                                    </div>
                                )}
                                {data.profile.allergies && (
                                    <div className="profile-tag-row">
                                        <span className="tag-label">Allergies:</span>
                                        {data.profile.allergies.split(',').map(a => (
                                            <span key={a} className="tag tag-red">{a.trim()}</span>
                                        ))}
                                    </div>
                                )}
                            </div>
                        </div>

                        {/* ── AI Pattern Flags ── */}
                        {data.ai_patterns?.length > 0 && (
                            <div className="ai-patterns-box">
                                <h3 className="section-title ai-title">🤖 AI Pattern Analysis</h3>
                                <ul className="pattern-list">
                                    {data.ai_patterns.map((p, i) => (
                                        <li key={i} className="pattern-item">{p}</li>
                                    ))}
                                </ul>
                            </div>
                        )}

                        {/* ── Visit Timeline ── */}
                        <h3 className="section-title">📋 Visit History ({data.total_visits} visits)</h3>
                        <div className="visit-timeline">
                            {data.visits.length === 0 && (
                                <p className="empty-msg">No previous visits recorded.</p>
                            )}
                            {data.visits.map((v, idx) => {
                                const prio = v.final_priority || v.ai_priority || 'NORMAL';
                                const isOpen = expandedVisit === idx;
                                return (
                                    <div
                                        key={v.appointment_id}
                                        className={`visit-card ${isOpen ? 'visit-open' : ''}`}
                                        style={{ borderLeft: `4px solid ${priorityColor[prio] || '#64748b'}` }}
                                    >
                                        <div className="visit-header" onClick={() => setExpandedVisit(isOpen ? null : idx)}>
                                            <div className="visit-date-col">
                                                <span className="visit-date">
                                                    {new Date(v.visit_date).toLocaleDateString('en-IN', {
                                                        day: '2-digit', month: 'short', year: 'numeric'
                                                    })}
                                                </span>
                                                {v.department && <span className="visit-dept">{v.department}</span>}
                                            </div>
                                            <div className="visit-right">
                                                <span className={`badge ${priorityClass[prio]}`}>{prio}</span>
                                                <span className="visit-chevron">{isOpen ? '▲' : '▼'}</span>
                                            </div>
                                        </div>

                                        {isOpen && (
                                            <div className="visit-body">
                                                {v.symptoms && (
                                                    <div className="visit-section">
                                                        <span className="vs-label">Symptoms</span>
                                                        <p>{v.symptoms}</p>
                                                    </div>
                                                )}
                                                {v.diagnosis && (
                                                    <div className="visit-section">
                                                        <span className="vs-label">Diagnosis</span>
                                                        <p>{v.diagnosis}</p>
                                                    </div>
                                                )}
                                                {v.doctor_notes && (
                                                    <div className="visit-section">
                                                        <span className="vs-label">Doctor Notes</span>
                                                        <p>{v.doctor_notes}</p>
                                                    </div>
                                                )}

                                                {v.prescriptions?.length > 0 && (
                                                    <div className="visit-section">
                                                        <span className="vs-label">💊 Medicines Prescribed</span>
                                                        <table className="inner-table">
                                                            <thead>
                                                                <tr>
                                                                    <th>Medicine</th>
                                                                    <th>Dosage</th>
                                                                    <th>Frequency</th>
                                                                    <th>Days</th>
                                                                </tr>
                                                            </thead>
                                                            <tbody>
                                                                {v.prescriptions.map(rx => (
                                                                    <tr key={rx.id}>
                                                                        <td>{rx.medicine_name}</td>
                                                                        <td>{rx.dosage || '—'}</td>
                                                                        <td>{rx.frequency || '—'}</td>
                                                                        <td>{rx.duration_days || '—'}</td>
                                                                    </tr>
                                                                ))}
                                                            </tbody>
                                                        </table>
                                                    </div>
                                                )}

                                                {v.equipment_used?.length > 0 && (
                                                    <div className="visit-section">
                                                        <span className="vs-label">🔬 Tests / Equipment Used</span>
                                                        <table className="inner-table">
                                                            <thead>
                                                                <tr><th>Test/Equipment</th><th>Result Summary</th></tr>
                                                            </thead>
                                                            <tbody>
                                                                {v.equipment_used.map(eq => (
                                                                    <tr key={eq.id}>
                                                                        <td>{eq.equipment_name}</td>
                                                                        <td>{eq.result_summary || '—'}</td>
                                                                    </tr>
                                                                ))}
                                                            </tbody>
                                                        </table>
                                                    </div>
                                                )}

                                                {v.follow_up_required && (
                                                    <div className="followup-badge">
                                                        📅 Follow-up required
                                                        {v.follow_up_date && ` by ${new Date(v.follow_up_date).toLocaleDateString('en-IN')}`}
                                                    </div>
                                                )}
                                            </div>
                                        )}
                                    </div>
                                );
                            })}
                        </div>
                    </>
                )}

                {!loading && !data && (
                    <div className="panel-error">Failed to load patient history.</div>
                )}
            </div>
        </div>
    );
}
