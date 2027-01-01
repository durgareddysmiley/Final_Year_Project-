"""
Modular Multilingual Translation & Normalization Service.
Supports English, Telugu (script & transliterated), and Hindi (script & transliterated).
Designed so an external translation API or LLM can be plugged in later.
"""

from typing import Tuple

SUPPORTED_LANGUAGES = ["English", "Telugu", "Hindi"]

# Common medical & symptom phrase mappings for Telugu and Hindi (both native script and Romanized)
MULTILINGUAL_MAP = {
    # Telugu (Romanized & Script)
    "jwaram": "fever",
    "జ్వరం": "fever",
    "daggu": "cough",
    "దగ్గు": "cough",
    "thala noppi": "headache",
    "tala noppi": "headache",
    "తలనొప్పి": "headache",
    "gonthu noppi": "sore throat",
    "గొంతు నొప్పి": "sore throat",
    "kadupu noppi": "stomach pain",
    "కడుపు నొప్పి": "stomach pain",
    "vanthulu": "vomiting",
    "వాంతులు": "vomiting",
    "chati noppi": "chest pain",
    "ఛాతీ నొప్పి": "chest pain",
    "oopiri": "breathing difficulty",
    "శ్వాస": "breathing difficulty",
    "charma": "skin",
    "durada": "itching",
    "దురద": "itching",
    "rendu rojulu": "2 days",
    "rendu rojula nundi": "for 2 days",
    "రెండు రోజుల నుండి": "for 2 days",
    "okka roju": "1 day",
    "ninna nundi": "since yesterday",
    "నిన్నటి నుండి": "since yesterday",
    "mariyu": "and",
    "మరియు": "and",
    "undi": "",
    "ఉంది": "",
    "naaku": "I have",
    "నాకు": "I have",
    "gatha nela": "last month",
    "గత నెల": "last month",

    # Hindi (Romanized & Script)
    "bukhar": "fever",
    "बुखार": "fever",
    "khansi": "cough",
    "खांसी": "cough",
    "sir dard": "headache",
    "सिर दर्द": "headache",
    "gale mein dard": "sore throat",
    "गले में दर्द": "sore throat",
    "pet dard": "stomach pain",
    "पेट दर्द": "stomach pain",
    "ulti": "vomiting",
    "उल्टी": "vomiting",
    "seene mein dard": "chest pain",
    "सीने में दर्द": "chest pain",
    "saans": "breathing difficulty",
    "सांस": "breathing difficulty",
    "khujli": "itching",
    "खुजली": "itching",
    "do din": "2 days",
    "do din se": "for 2 days",
    "दो दिन से": "for 2 days",
    "kal se": "since yesterday",
    "कल से": "since yesterday",
    "aur": "and",
    "और": "and",
    "mujhe": "I have",
    "मुझे": "I have",
    "pichle mahine": "last month",
    "पिछले महीने": "last month",
}


def normalize_to_english(text: str, language: str = "English") -> Tuple[str, str]:
    """
    Normalizes Telugu or Hindi (script or transliterated) into English medical terms
    for downstream symptom extraction, while preserving the original text.
    Returns (normalized_english_text, detected_language).
    """
    if not text:
        return "", language

    normalized = text
    # Sort keys by length descending so multi-word phrases match before single words
    for src, target in sorted(MULTILINGUAL_MAP.items(), key=lambda x: len(x[0]), reverse=True):
        if src in normalized.lower():
            # Case-insensitive replacement
            import re
            normalized = re.sub(re.escape(src), target, normalized, flags=re.IGNORECASE)

    # Clean up extra whitespace
    normalized = " ".join(normalized.split())
    return normalized, language
