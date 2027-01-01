import React, { useState, useRef } from 'react';

const LANG_CODES = {
  English: 'en-US',
  Telugu: 'te-IN',
  Hindi: 'hi-IN',
};

export default function VoiceAssistant({ onAnalysisComplete }) {
  const [language, setLanguage] = useState('English');
  const [inputMode, setInputMode] = useState('voice'); // 'voice' | 'text'
  const [isRecording, setIsRecording] = useState(false);
  const [rawText, setRawText] = useState('');
  const [isEditing, setIsEditing] = useState(false);
  const [needsConfirmation, setNeedsConfirmation] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const recognitionRef = useRef(null);

  const startRecording = () => {
    setError('');
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
      setError('Browser Speech Recognition is not supported here. Please use Type mode or Chrome/Edge.');
      return;
    }

    const recognition = new SpeechRecognition();
    recognition.lang = LANG_CODES[language] || 'en-US';
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;

    recognition.onstart = () => setIsRecording(true);
    recognition.onresult = (event) => {
      const transcript = event.results[0][0].transcript;
      setRawText(transcript);
      setNeedsConfirmation(true);
      setIsRecording(false);
    };
    recognition.onerror = (event) => {
      setError(`Speech recognition error: ${event.error}. You can type your problem instead.`);
      setIsRecording(false);
    };
    recognition.onend = () => setIsRecording(false);

    recognitionRef.current = recognition;
    recognition.start();
  };

  const stopRecording = () => {
    if (recognitionRef.current) {
      recognitionRef.current.stop();
    }
    setIsRecording(false);
  };

  const handleConfirmAndAnalyze = async () => {
    if (!rawText.trim()) {
      setError('Please enter or record your symptoms first.');
      return;
    }
    setLoading(true);
    setError('');
    try {
      const res = await fetch('http://127.0.0.1:8000/ai/analyze-symptoms', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          text: rawText,
          language,
          input_method: inputMode,
          transcribed_text: inputMode === 'voice' ? rawText : null,
          is_confirmed: true,
        }),
      });
      if (!res.ok) {
        const errData = await res.json();
        throw new Error(errData.detail || 'Failed to analyze symptoms');
      }
      const data = await res.json();
      setNeedsConfirmation(false);
      setIsEditing(false);
      if (onAnalysisComplete) onAnalysisComplete(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="card">
      <h2>🤖 Multilingual AI Voice & Text Health Assistant</h2>
      <p style={{ color: 'var(--muted)', marginBottom: '1rem' }}>
        Please tell me what health problem you are experiencing. You can speak or type in your preferred language.
      </p>

      <div className="grid-2">
        <div className="input-group">
          <label>🌐 Preferred Language</label>
          <select value={language} onChange={(e) => setLanguage(e.target.value)}>
            <option value="English">English</option>
            <option value="Telugu">Telugu (తెలుగు)</option>
            <option value="Hindi">Hindi (हिन्दी)</option>
          </select>
        </div>

        <div className="input-group">
          <label>Input Method</label>
          <div style={{ display: 'flex', gap: '0.75rem' }}>
            <button
              type="button"
              className={`btn ${inputMode === 'voice' ? 'btn-primary' : 'btn-secondary'}`}
              onClick={() => setInputMode('voice')}
            >
              🎤 Speak Your Problem
            </button>
            <button
              type="button"
              className={`btn ${inputMode === 'text' ? 'btn-primary' : 'btn-secondary'}`}
              onClick={() => {
                setInputMode('text');
                setNeedsConfirmation(true);
              }}
            >
              ⌨ Type Your Problem
            </button>
          </div>
        </div>
      </div>

      {inputMode === 'voice' && (
        <div style={{ margin: '1rem 0' }}>
          {!isRecording ? (
            <button type="button" className="btn btn-voice" onClick={startRecording}>
              🎤 Start Speaking ({language})
            </button>
          ) : (
            <button type="button" className="btn btn-voice recording" onClick={stopRecording}>
              ⏹ Stop Recording...
            </button>
          )}
        </div>
      )}

      {(needsConfirmation || inputMode === 'text') && (
        <div className="input-group" style={{ marginTop: '1rem' }}>
          <label>
            {inputMode === 'voice' ? 'Transcribed Text (Please review & confirm):' : 'Describe your symptoms:'}
          </label>
          <textarea
            rows={3}
            value={rawText}
            onChange={(e) => setRawText(e.target.value)}
            readOnly={inputMode === 'voice' && !isEditing}
            placeholder={
              language === 'Telugu'
                ? 'Example: Naaku rendu rojula nundi jwaram mariyu headache undi'
                : language === 'Hindi'
                ? 'Example: Mujhe do din se bukhar aur khansi hai'
                : 'Example: I have fever, cough and sore throat for two days.'
            }
          />
          <div style={{ display: 'flex', gap: '0.75rem', marginTop: '0.75rem', flexWrap: 'wrap' }}>
            {inputMode === 'voice' && (
              <>
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={() => setIsEditing(!isEditing)}
                >
                  {isEditing ? 'Done Editing' : '✏ Edit'}
                </button>
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={() => {
                    setRawText('');
                    setNeedsConfirmation(false);
                    startRecording();
                  }}
                >
                  🔄 Record Again
                </button>
              </>
            )}
            <button
              type="button"
              className="btn btn-primary"
              onClick={handleConfirmAndAnalyze}
              disabled={loading}
            >
              {loading ? 'Analyzing...' : '✅ Confirm & Analyze'}
            </button>
          </div>
        </div>
      )}

      {error && <div className="emergency-banner">{error}</div>}
    </div>
  );
}
