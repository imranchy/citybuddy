"""Deterministic normalisation and validation. Nothing here guesses a value."""

import re
import unicodedata
from urllib.parse import urlsplit

UNKNOWN_ADDRESS = "Address unavailable"

_OH_COMMENT = re.compile(r'"[^"]*"')
_OH_TOKEN = re.compile(
    r"24/7|\d{1,2}:\d{2}\+?|\b(?:Mo|Tu|We|Th|Fr|Sa|Su|PH|SH|Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec"
    r"|easter|week|days?|off|closed|open|unknown|sunrise|sunset|dawn|dusk)\b|\b\d{4}\b|\b\d{1,2}\b|[\s,;:+\-|/()\[\]]"
)
_COMPANY = re.compile(
    r"\b(s\.?\s?r\.?\s?l|s\.?\s?a\.?\s?s|s\.?\s?n\.?\s?c|s\.?\s?p\.?\s?a|srls|coop|soc|ltd|gmbh|inc|group|gruppo"
    r"|comune|citt[aà]|universit|politecnico|fondazione|associazione|parrocchia|comitato|regione|museo|musei|arci|aps|asd|onlus"
    r"|ristorante|bar|caff[eè]|pizzeria|hotel|teatro|circolo|italia|torino|torinese|servizi|gestione|bakery|retail"
    r"|centro|bibliotec\w*|oratorio|diocesi|suore|salesian\w*|congregazione|mercat\w*|supermercat\w*|palestre|chiesa)\b",
    re.I,
)

SECURITY_PATTERNS = {
    "prompt_injection": re.compile(
        r"ignore (?:all |any |the )?(?:previous|prior|above)|disregard (?:all|the|previous)|system prompt|you are now\b"
        r"|act as (?:an?|the) |ignora (?:tutte )?le istruzioni|developer message|<\|im_start\|>|\[/?INST\]", re.I),
    "html_or_script": re.compile(r"<\s*(?:script|iframe|object|embed|img|svg|style|link|meta)\b|javascript:|\bon(?:error|load|click)\s*=|data:text/html", re.I),
    "sql_like": re.compile(r"\bunion\s+select\b|;\s*drop\s+table|\bor\s+1\s*=\s*1\b|xp_cmdshell|information_schema", re.I),
    "credential_like": re.compile(r"\bsk-[A-Za-z0-9_-]{20,}|\bAKIA[0-9A-Z]{16}\b|\bhf_[A-Za-z0-9]{25,}|lsv2_\w{20,}|-----BEGIN [A-Z ]*PRIVATE KEY"),
    "executable_link": re.compile(r"https?://\S+\.(?:exe|msi|bat|cmd|ps1|scr|jar|apk|dmg|sh)(?:\?|$|\s)", re.I),
}
PERSONAL_PATTERNS = {
    "email": re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"),
    "phone": re.compile(r"(?<![\d/.])(?:\+39[\s.-]?)?(?:0\d{1,3}|3\d{2})[\s./-]?\d{5,8}(?!\d)"),
}


def clean_text(value: str | None) -> str | None:
    if value is None:
        return None
    return " ".join(unicodedata.normalize("NFC", value).split()) or None


def match_key(value: str | None) -> str:
    """Accent-, case- and punctuation-insensitive key used only for comparison."""

    folded = unicodedata.normalize("NFKD", value or "").casefold().replace("&", " e ")
    folded = "".join(char for char in folded if not unicodedata.combining(char))
    return " ".join(re.sub(r"[^\w]+", " ", folded).split())


def normalize_address(value: str | None) -> str | None:
    cleaned = clean_text(value)
    return None if cleaned in (None, UNKNOWN_ADDRESS) else cleaned


def address_key(value: str | None) -> tuple[str, str | None] | None:
    """Split an address into a comparable street and house number."""

    key = match_key(value)
    if not key:
        return None
    match = re.match(r"^(.*?\D)\s*(\d+)\s*(.*)$", key)
    if not match or not re.search(r"[a-z]{3}", match[1]):
        return key, None
    return match[1].strip(), match[2]


def compare_addresses(first: str | None, second: str | None) -> str:
    a, b = address_key(first), address_key(second)
    if a is None or b is None or a[1] is None or b[1] is None:
        return "unknown"
    if a == b:
        return "same"
    return "conflict"


def normalize_website(value: str | None) -> tuple[str | None, str | None]:
    """Return (url, problem). Only a missing scheme is repaired."""

    cleaned = clean_text(value)
    if cleaned is None:
        return None, None
    problem = None
    if not re.match(r"^[a-z][a-z0-9+.-]*:", cleaned, re.I):
        cleaned, problem = f"http://{cleaned}", "missing_scheme_repaired"
    parts = urlsplit(cleaned)
    host = parts.hostname or ""
    if (
        parts.scheme.lower() not in {"http", "https"} or " " in cleaned or ";" in cleaned
        or not re.fullmatch(r"(?:[\w-]+\.)+[^\W\d_]{2,}", host)
    ):
        return None, "invalid"
    if parts.username or parts.password:
        return None, "embedded_credentials"
    return cleaned, problem


def check_opening_hours(value: str | None) -> str:
    """missing, ok, comment_only or malformed. Based on the OSM opening_hours syntax."""

    if not clean_text(value):
        return "missing"
    without_comments = _OH_COMMENT.sub("", value)
    if not without_comments.strip(" ;,|"):
        return "comment_only"
    if _OH_TOKEN.sub("", without_comments):
        return "malformed"
    for hours, minutes in re.findall(r"(\d{1,2}):(\d{2})", without_comments):
        if int(hours) > 48 or int(minutes) > 59:
            return "malformed"
    return "ok"


def looks_like_personal_name(value: str | None) -> bool:
    """Flag operators that may be a private person. It is a review hint, not a fact."""

    cleaned = clean_text(value) or ""
    if not cleaned or _COMPANY.search(cleaned):
        return False
    words = cleaned.replace("'", "").split()
    return 2 <= len(words) <= 4 and all(re.fullmatch(r"[^\W\d_]+\.?", w) and w[0].isupper() for w in words)


def security_findings(text: str | None) -> list[str]:
    return [name for name, pattern in SECURITY_PATTERNS.items() if text and pattern.search(text)]


def personal_data_findings(text: str | None) -> list[str]:
    return [name for name, pattern in PERSONAL_PATTERNS.items() if text and pattern.search(text)]
