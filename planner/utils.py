import re

_WORD_ALIASES = {
    "saint": "st",
    "sainte": "ste",
    "ft": "fort",
    "mt": "mount",
}


def normalize_place_name(value: str) -> str:
    words = re.findall(r"[a-z0-9]+", value.lower())
    return "".join(_WORD_ALIASES.get(word, word) for word in words)
