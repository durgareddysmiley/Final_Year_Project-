"""
Structured Symptom Extraction & Emergency Safety Notice Service.
Does NOT assign queue priority, urgency scores, or medical diagnoses.
"""

import re
from typing import List, Optional, Dict, Any

KNOWN_SYMPTOMS = [
    "fever", "cough", "sore throat", "headache", "stomach pain",
    "vomiting", "nausea", "chest pain", "breathing difficulty",
    "shortness of breath", "skin rash", "itching", "red patches",
    "joint pain", "swelling", "dizziness", "fatigue", "weakness",
    "bleeding", "vision problem", "eye pain", "back pain"
]

EMERGENCY_PHRASES = [
    "severe chest pain",
    "chest pain",
    "severe breathing difficulty",
    "cannot breathe",
    "loss of consciousness",
    "unconscious",
    "severe bleeding",
    "heavy bleeding",
    "stroke",
    "paralysis",
    "seizure",
]

EMERGENCY_SAFETY_MESSAGE = (
    "Some of the symptoms you entered may require immediate medical attention. "
    "Please seek emergency medical care instead of waiting for a routine appointment."
)


def extract_structured_symptoms(
    normalized_text: str,
    original_text: str,
    language: str = "English",
    transcribed_text: Optional[str] = None,
) -> Dict[str, Any]:
    lower_text = normalized_text.lower()

    # 1. Extract symptoms
    found_symptoms: List[str] = []
    for sym in KNOWN_SYMPTOMS:
        if sym in lower_text:
            found_symptoms.append(sym.capitalize())

    if not found_symptoms and normalized_text.strip():
        found_symptoms.append("General discomfort (see patient description)")

    # 2. Extract duration
    duration = "Not provided"
    duration_patterns = [
        r"(\d+\s*(?:day|days|week|weeks|month|months|hour|hours))",
        r"(since yesterday|today|last night|two days|three days|one day|a week)",
    ]
    for pat in duration_patterns:
        match = re.search(pat, lower_text)
        if match:
            duration = match.group(1)
            break

    # 3. Extract severity if explicitly provided
    severity = "Not provided"
    for sev in ["severe", "mild", "moderate", "high", "intense"]:
        if sev in lower_text:
            severity = sev.capitalize()
            break

    # 4. Check if previous visit is mentioned
    prev_visit_keywords = ["last month", "previous", "before", "earlier", "again", "visited"]
    previous_visit_mentioned = any(kw in lower_text for kw in prev_visit_keywords)

    # 5. Emergency Safety Notice (NO priority scoring, NO ranking, NO diagnosis)
    emergency_notice = None
    if any(phrase in lower_text for phrase in EMERGENCY_PHRASES):
        emergency_notice = EMERGENCY_SAFETY_MESSAGE

    return {
        "symptoms": found_symptoms,
        "duration": duration,
        "severity_if_provided": severity,
        "language": language,
        "previous_visit_mentioned": previous_visit_mentioned,
        "patient_description": original_text,
        "original_text": original_text,
        "transcribed_text": transcribed_text,
        "normalized_english_text": normalized_text,
        "emergency_safety_notice": emergency_notice,
    }
