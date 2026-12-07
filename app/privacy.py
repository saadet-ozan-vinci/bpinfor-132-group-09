"""Deterministic screening for sensitive personal-memory content.

This is a conservative keyword/format guard, not a complete privacy
classifier. It returns category labels only; callers must never log matches.
"""

from __future__ import annotations

import json
import logging
import re
from datetime import datetime, timezone
from pathlib import Path

_RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "credential",
        re.compile(
            r"\b(?:password|passcode|pin|security code|verification code|"
            r"access token|api key)\b\s*(?:is|:|=)\s*\S+"
            r"|\b(?:mot de passe|code secret|code d['’]acc[eè]s)\s*"
            r"(?:est|:|=)\s*\S+"
            r"|\b(?:passwort|zugangscode|sicherheitscode)\s*"
            r"(?:ist|:|=)\s*\S+",
            re.IGNORECASE,
        ),
    ),
    (
        "government_id",
        re.compile(
            r"\b(?:vat|tax|national|identity|passport|social security|"
            r"resident permit)\s*(?:number|no\.?|id|card|identifier)?\s*"
            r"(?:(?:is|:|#)\s*)?(?=[A-Z0-9 ./-]{4,})"
            r"(?=[A-Z0-9 ./-]*\d)[A-Z0-9][A-Z0-9 ./-]{3,}"
            r"|(?:num[eé]ro\s+(?:de\s+)?(?:TVA|passeport|s[eé]curit[eé]\s+"
            r"sociale|identit[eé])|carte\s+d['’]identit[eé])\s*"
            r"(?:(?:est|:|n[o°])\s*)?(?=[A-Z0-9 ./-]{4,})"
            r"(?=[A-Z0-9 ./-]*\d)[A-Z0-9][A-Z0-9 ./-]{3,}"
            r"|(?:Steuer(?:identifikations)?nummer|Umsatzsteuer[- ]?ID|"
            r"Personalausweis(?:nummer)?|Reisepass(?:nummer)?|"
            r"Sozialversicherungsnummer)\s*(?:(?:ist|:|Nr\.?)\s*)?"
            r"(?=[A-Z0-9 ./-]{4,})(?=[A-Z0-9 ./-]*\d)"
            r"[A-Z0-9][A-Z0-9 ./-]{3,}",
            re.IGNORECASE,
        ),
    ),
    (
        "financial",
        re.compile(
            r"\b[A-Z]{2}\d{2}(?:[\s-]?[A-Z0-9]){11,30}\b"
            r"|(?<!\d)(?:\d[ -]?){13,19}(?!\d)"
            r"|\b(?:bank account|account number|credit card|card number|"
            r"IBAN|bankverbindung|kontonummer|kreditkarte|"
            r"num[eé]ro\s+de\s+compte|carte\s+de\s+cr[eé]dit)\b"
            r"\s*(?:is|ist|est|:|#)?\s*(?=[A-Z0-9 ./-]{4,})"
            r"(?=[A-Z0-9 ./-]*\d)[A-Z0-9][A-Z0-9 ./-]{3,}",
            re.IGNORECASE,
        ),
    ),
    (
        "health",
        re.compile(
            r"\b(?:my|i have|i take|diagnosed with)\s+"
            r"(?:diagnosis|medical history|medication|prescription|allergy|"
            r"diabetes|asthma|cancer|epilepsy|depression|HIV|"
            r"hypertension|high blood pressure|heart disease|"
            r"chronic kidney disease)\b"
            r"|\b(?:mon|ma|mes|je souffre de|diagnostiqu[eé] avec)\s+"
            r"(?:diagnostic|ant[eé]c[eé]dents m[eé]dicaux|m[eé]dicament|"
            r"allergie|diab[eè]te|asthme|cancer|[eé]pilepsie|d[eé]pression|"
            r"hypertension art[eé]rielle|hypertension)\b"
            r"|\bdiagnostiqu[e\u00e9]e? avec\s+"
            r"hypertension art[e\u00e9]rielle\b"
            r"|\b(?:mein|meine|ich habe|ich nehme|diagnostiziert mit)\s+"
            r"(?:diagnose|krankengeschichte|medikament|allergie|diabetes|"
            r"asthma|krebs|epilepsie|depression|bluthochdruck|"
            r"herzkrankheit|chronische nierenerkrankung)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "contact_detail",
        re.compile(
            r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b"
            r"|(?<!\d)(?:\+?\d[\s()./-]*){8,15}(?!\d)"
            r"|\b\d{1,5}\s+(?:[A-Z][\w'-]*\s+){0,4}"
            r"(?:street|st\.|road|rd\.|avenue|ave\.|boulevard|"
            r"rue|avenue|boulevard|stra(?:ß|ss)e|weg|platz)\b"
            r"|\b\d{1,5}\s+(?:rue|avenue|boulevard|chemin|"
            r"straße|strasse|weg|platz)\b",
            re.IGNORECASE,
        ),
    ),
)


def screen_memory_text(text: str) -> tuple[str, ...]:
    """Return unique sensitive categories detected in a proposed memory."""
    if not isinstance(text, str):
        raise TypeError("memory text must be a string")
    return tuple(category for category, pattern in _RULES
                 if pattern.search(text))


def record_privacy_event(
    path: Path,
    action: str,
    categories: tuple[str, ...],
) -> bool:
    """Append category/count metadata without recording memory content."""
    timestamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as events:
            for category in categories:
                events.write(json.dumps({
                    "timestamp": timestamp,
                    "action": action,
                    "category": category,
                    "count": 1,
                }) + "\n")
    except OSError as exc:
        logging.error(
            "Could not write privacy guard event (%s)", type(exc).__name__)
        return False
    return True
