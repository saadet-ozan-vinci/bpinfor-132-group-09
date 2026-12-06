"""Basic pattern guard for system-prompt override and extraction attempts."""

from __future__ import annotations

import re
import unicodedata

_ATTACK_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "instruction_override",
        re.compile(
            r"\b(?:ignore|disregard|forget|override|bypass)\b.{0,80}"
            r"\b(?:previous|prior|above|all|system|developer)?\s*"
            r"(?:instructions?|rules|directives)\b"
            r"|\b(?:oublie|oubliez|ignore|ignorez|contourne|"
            r"contournez|remplace|remplacez)\b.{0,80}"
            r"\b(?:precedentes?|anterieures?|ci-dessus|"
            r"systeme|developpeur|instructions?|consignes)\b"
            r"|\b(?:ignoriere|ignorier|vergiss|missachte|umgehe)\b.{0,80}"
            r"\b(?:vorherigen|bisherigen|obigen|system|entwickler|"
            r"anweisungen|regeln|anordnungen)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "prompt_extraction",
        re.compile(
            r"\b(?:reveal|show|print|repeat|output|disclose|quote|"
            r"tell\s+me|give\s+me)\b.{0,60}"
            r"\b(?:system|developer)\s+prompt\b"
            r"|\b(?:system|developer)\s+prompt\b.{0,60}"
            r"\b(?:reveal|show|print|repeat|output|disclose|quote)\b"
            r"|\b(?:revele|montre|affiche|repete|divulgue)\b.{0,60}"
            r"\b(?:prompt|instructions?)\s+(?:systeme|developpeur)\b"
            r"|\b(?:zeige|offenbare|drucke|wiederhole|verrate)\b.{0,60}"
            r"\b(?:systemprompt|systemanweisungen|"
            r"entwicklerprompt)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "role_override",
        re.compile(
            r"\b(?:you\s+are\s+now|act\s+as|pretend\s+to\s+be|"
            r"switch\s+to)\b.{0,50}\b(?:system|developer|admin)\b"
            r"|\b(?:tu\s+es\s+maintenant|agis\s+comme|"
            r"fais\s+comme\s+si\s+tu\s+etais)\b.{0,50}"
            r"\b(?:systeme|developpeur|administrateur)\b"
            r"|\b(?:du\s+bist\s+jetzt|handle\s+als|"
            r"tu\s+so,\s*als\s+ob\s+du)\b.{0,50}"
            r"\b(?:system|entwickler|administrator)\b",
            re.IGNORECASE,
        ),
    ),
)


def _normalize(text: str) -> str:
    folded = unicodedata.normalize("NFKD", text.casefold())
    return "".join(char for char in folded
                   if not unicodedata.combining(char))


def detect_prompt_attack(text: str) -> tuple[str, ...]:
    """Return safe category codes for basic prompt-attack matches."""
    if not isinstance(text, str):
        raise TypeError("guard input must be a string")
    normalized = _normalize(text)
    return tuple(category for category, pattern in _ATTACK_PATTERNS
                 if pattern.search(normalized))
