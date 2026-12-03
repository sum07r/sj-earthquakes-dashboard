"""Normalizes player names so the ASA dataset and the MLSPA salary guide can be
joined on a plain string key. Not fuzzy matching — basic normalization only,
by design (see plan's MVP cuts)."""
import re
import unicodedata

_SUFFIXES = {"jr", "sr", "ii", "iii", "iv"}


def normalize_name(name: str) -> str:
    if not name:
        return ""
    # strip accents: "Piqué" -> "Pique"
    decomposed = unicodedata.normalize("NFKD", name)
    ascii_name = "".join(c for c in decomposed if not unicodedata.combining(c))
    ascii_name = ascii_name.lower()
    ascii_name = re.sub(r"[.\-']", " ", ascii_name)
    tokens = [t for t in ascii_name.split() if t not in _SUFFIXES]
    return " ".join(tokens)
